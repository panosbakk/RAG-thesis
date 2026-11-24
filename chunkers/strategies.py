from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import numpy as np
import ollama

CHUNK_STRATEGIES = ["fixed", "recursive", "semantic", "proposition", "raptor"]
DEFAULT_OLLAMA_MODEL = "nemotron-3-nano:4b"
CACHE_DIR = Path("./.chunk_cache")


def tokenize(text: str) -> list[str]:
    return re.findall(r"\b[a-zA-ZΑ-Ωα-ω0-9]{2,}\b", text.lower())


def _make_chunk(source_name: str, text: str, strategy: str, extra: dict | None = None) -> dict:
    cleaned = text.strip()
    chunk = {
        "source": source_name,
        "content": cleaned,
        "tokens": tokenize(cleaned),
        "strategy": strategy,
    }
    if extra:
        chunk.update(extra)
    return chunk


def _cache_key(prefix: str, payload: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.md5(payload.encode("utf-8")).hexdigest()
    return CACHE_DIR / f"{prefix}_{digest}.json"


def _read_cache(path: Path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def _write_cache(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _chat_text(
    prompt: str,
    system: str,
    model: str = DEFAULT_OLLAMA_MODEL,
    temperature: float = 0.1,
    think: bool = False,
    num_predict: int = 512,
) -> str:
    response = ollama.chat(
        model=model,
        think=think,
        options={
            "temperature": temperature,
            "num_predict": num_predict,
        },
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    )
    return response["message"]["content"].strip()


# --- 1. Fixed chunking ---
def chunk_fixed(
    text: str,
    source_name: str,
    max_words: int = 80,
    overlap: int = 15,
    min_words: int = 8,
) -> list[dict]:
    words = text.split()
    if not words:
        return []

    step = max(1, max_words - overlap)
    chunks: list[dict] = []

    for i in range(0, len(words), step):
        piece = words[i : i + max_words]
        if len(piece) >= min_words:
            chunks.append(_make_chunk(source_name, " ".join(piece), "fixed"))
        if i + max_words >= len(words):
            break

    return chunks


# --- 2. Recursive chunking ---
def chunk_recursive(
    text: str,
    source_name: str,
    max_words: int = 80,
    overlap: int = 15,
    min_words: int = 8,
    separators: list[str] | None = None,
) -> list[dict]:
    seps = separators or ["\n\n", "\n", ". ", " "]

    def _split(segment: str, sep_idx: int) -> list[str]:
        cleaned = segment.strip()
        if not cleaned:
            return []
        if len(cleaned.split()) <= max_words or sep_idx >= len(seps):
            return [
                c["content"]
                for c in chunk_fixed(cleaned, source_name, max_words=max_words, overlap=overlap, min_words=1)
            ]

        sep = seps[sep_idx]
        merged: list[str] = []
        current = ""

        for part in cleaned.split(sep):
            candidate = f"{current}{sep}{part}" if current else part
            if len(candidate.split()) <= max_words:
                current = candidate
            else:
                if current.strip():
                    merged.append(current.strip())
                merged.extend(_split(part, sep_idx + 1))
                current = ""

        if current.strip():
            merged.append(current.strip())
        return merged

    raw_blocks = _split(text, 0)
    chunks: list[dict] = []

    for idx, block in enumerate(raw_blocks):
        if idx > 0 and overlap > 0:
            tail = " ".join(raw_blocks[idx - 1].split()[-overlap:])
            block = f"{tail} {block}".strip()
        if len(block.split()) >= min_words:
            chunks.append(_make_chunk(source_name, block, "recursive"))

    return chunks


# --- 3. Semantic chunking ---
def chunk_semantic(
    text: str,
    source_name: str,
    max_words: int = 160,
    min_words: int = 8,
    threshold: float = 0.25,
) -> list[dict]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}", text.strip()) if s.strip()]
    if not sentences:
        return []

    groups: list[list[str]] = [[sentences[0]]]
    prev_tokens = set(tokenize(sentences[0]))

    for sent in sentences[1:]:
        curr_tokens = set(tokenize(sent))
        union = prev_tokens | curr_tokens
        sim = (len(prev_tokens & curr_tokens) / len(union)) if union else 0.0
        group_words = sum(len(x.split()) for x in groups[-1])

        if sim < threshold or (group_words + len(sent.split()) > max_words):
            groups.append([sent])
        else:
            groups[-1].append(sent)
        prev_tokens = curr_tokens

    chunks: list[dict] = []
    for grp in groups:
        merged = " ".join(grp).strip()
        if len(merged.split()) >= min_words:
            chunks.append(_make_chunk(source_name, merged, "semantic"))

    return chunks


# --- 4. Proposition chunking (Dense X Retrieval) ---
def _extract_propositions_from_passage(
    passage: str,
    source_name: str,
    model: str = DEFAULT_OLLAMA_MODEL,
    think: bool = False,
) -> list[str]:
    cache_file = _cache_key("prop", f"{model}::think={think}::{source_name}::{passage}")
    cached = _read_cache(cache_file)
    if cached is not None:
        return cached

    system_prompt = (
        "Decompose the text into short, atomic, self-contained factual propositions. "
        "Resolve pronouns and ambiguous references using the passage context. "
        "Output ONLY one proposition per line, with no bullets, numbers, or commentary."
    )
    raw = _chat_text(
        passage,
        system=system_prompt,
        model=model,
        temperature=0.0,
        think=think,
        num_predict=512,
    )
    props = [
        re.sub(r"^[-*•\d.)\s]+", "", line).strip()
        for line in raw.splitlines()
        if line.strip()
    ]
    _write_cache(cache_file, props)
    return props


def chunk_proposition(
    text: str,
    source_name: str,
    max_words: int = 500,
    min_words: int = 4,
    model: str = DEFAULT_OLLAMA_MODEL,
    think: bool = False,
) -> list[dict]:
    if not text.strip():
        return []

    passages = [
        b["content"]
        for b in chunk_recursive(text, source_name, max_words=max_words, overlap=0, min_words=1)
    ]

    chunks: list[dict] = []
    for passage in passages:
        try:
            propositions = _extract_propositions_from_passage(
                passage,
                source_name,
                model=model,
                think=think,
            )
        except Exception:
            propositions = [s.strip() for s in re.split(r"(?<=[.!?])\s+", passage) if s.strip()]

        for prop in propositions:
            if len(prop.split()) >= min_words:
                chunks.append(_make_chunk(source_name, prop, "proposition"))

    return chunks


# --- 5. RAPTOR chunking (hierarchical cluster summaries + leaf chunks) ---
def _tf_vectors(texts: list[str]) -> np.ndarray:
    tokenized = [tokenize(t) for t in texts]
    vocab = sorted({tok for doc in tokenized for tok in doc})
    if not vocab:
        return np.zeros((len(texts), 1), dtype=np.float32)

    idx_map = {term: i for i, term in enumerate(vocab)}
    mat = np.zeros((len(texts), len(vocab)), dtype=np.float32)
    for row, toks in enumerate(tokenized):
        if not toks:
            continue
        counts = Counter(toks)
        for term, cnt in counts.items():
            mat[row, idx_map[term]] = cnt / len(toks)

    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return mat / norms


def _cluster_indices(vecs: np.ndarray, cluster_size: int = 4, sim_threshold: float = 0.15) -> list[list[int]]:
    n = len(vecs)
    visited = [False] * n
    clusters: list[list[int]] = []

    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        group = [i]
        sims = vecs @ vecs[i]

        ranked = sorted(
            [j for j in range(n) if not visited[j] and sims[j] >= sim_threshold],
            key=lambda j: float(sims[j]),
            reverse=True,
        )
        for j in ranked[: cluster_size - 1]:
            visited[j] = True
            group.append(j)

        clusters.append(group)

    return clusters


def _summarize_cluster(
    cluster_texts: list[str],
    source_name: str,
    level: int,
    model: str = DEFAULT_OLLAMA_MODEL,
    think: bool = False,
) -> str:
    joined = "\n---\n".join(cluster_texts)
    cache_file = _cache_key("raptor", f"{model}::think={think}::L{level}::{source_name}::{joined}")
    cached = _read_cache(cache_file)
    if cached is not None:
        return cached

    system_prompt = (
        "Synthesize the following related text segments into a concise, factual summary "
        "preserving key entities, metrics, steps, and decisions."
    )
    summary = _chat_text(
        joined,
        system=system_prompt,
        model=model,
        temperature=0.1,
        think=think,
        num_predict=512,
    )
    _write_cache(cache_file, summary)
    return summary


def chunk_raptor(
    text: str,
    source_name: str,
    max_words: int = 350,
    overlap: int = 15,
    min_words: int = 8,
    max_levels: int = 1,
    cluster_size: int = 6,
    model: str = DEFAULT_OLLAMA_MODEL,
    think: bool = False,
) -> list[dict]:
    leaves = chunk_recursive(
        text,
        source_name=source_name,
        max_words=max_words,
        overlap=overlap,
        min_words=min_words,
    )
    if not leaves:
        return []

    all_chunks: list[dict] = [
        {**leaf, "strategy": "raptor", "level": 0, "node_type": "leaf"}
        for leaf in leaves
    ]

    current_texts = [leaf["content"] for leaf in leaves]
    for level in range(1, max_levels + 1):
        if len(current_texts) < 2:
            break

        vecs = _tf_vectors(current_texts)
        clusters = _cluster_indices(vecs, cluster_size=cluster_size)
        next_texts: list[str] = []

        for group in clusters:
            if len(group) < 2:
                continue
            group_items = [current_texts[idx] for idx in group]
            try:
                summary = _summarize_cluster(
                    group_items,
                    source_name,
                    level=level,
                    model=model,
                    think=think,
                )
            except Exception:
                summary = " ".join(group_items)

            if summary.strip():
                next_texts.append(summary.strip())
                all_chunks.append(
                    _make_chunk(
                        source_name=source_name,
                        text=summary.strip(),
                        strategy="raptor",
                        extra={"level": level, "node_type": "summary"},
                    )
                )

        if not next_texts:
            break
        current_texts = next_texts

    return all_chunks


# --- Dispatcher ---
def chunk_text(
    text: str,
    source_name: str,
    max_words: int = 80,
    overlap: int = 15,
    strategy: str = "fixed",
    model: str = DEFAULT_OLLAMA_MODEL,
    think: bool = False,
) -> list[dict]:
    if strategy == "fixed":
        return chunk_fixed(text, source_name, max_words=max_words, overlap=overlap)
    if strategy == "recursive":
        return chunk_recursive(text, source_name, max_words=max_words, overlap=overlap)
    if strategy == "semantic":
        return chunk_semantic(text, source_name, max_words=max_words)
    if strategy == "proposition":
        return chunk_proposition(
            text,
            source_name,
            max_words=max_words,
            model=model,
            think=think,
        )
    if strategy == "raptor":
        return chunk_raptor(
            text,
            source_name,
            max_words=max_words,
            overlap=overlap,
            model=model,
            think=think,
        )
    raise ValueError(f"Unsupported chunking strategy: {strategy}")