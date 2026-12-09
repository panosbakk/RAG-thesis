import logging
import streamlit as st

from chunkers import create_chunker
from embedders import create_embedder
from llm_client import LLMClient, LLMError
from loaders import load_files
from retrievers import RETRIEVER_OPTIONS, create_retriever


logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
DATA_DIR = "./DATA"
MAX_FILES = 10
CHUNK_STRATEGIES = ["recursive", "fixed", "semantic", "proposition"]
EMBEDDER_OPTIONS = ["sbert", "e5", "m3"]
DEFAULT_OLLAMA_MODEL = "nemotron-3-nano:4b"

RAG_SYSTEM_PROMPT = (
    "You are a precise research assistant. Answer the user's question using ONLY "
    "the provided context below. If the answer cannot be found in the context, state "
    "'I cannot find the answer in the provided documents.'"
)


def _normalize_retrieved_chunks(raw_results):
    """
    Normalize retriever outputs into a list of chunk dictionaries with
    'source' and 'content' keys for prompt construction and UI display.

    Args:
        raw_results: List of chunk dicts or RetrievalResult objects.

    Returns:
        List of dictionaries containing 'source', 'content', and optional 'score'.
    """
    normalized = []
    for item in raw_results:
        if isinstance(item, dict):
            normalized.append(
                {
                    "source": item.get("source", "unknown"),
                    "content": item.get("content", ""),
                    "score": item.get("score"),
                }
            )
        elif hasattr(item, "chunk") and isinstance(item.chunk, dict):
            score = getattr(item, "score", None)
            normalized.append(
                {
                    "source": item.chunk.get("source", "unknown"),
                    "content": item.chunk.get("content", ""),
                    "score": score,
                }
            )
    return normalized


def _build_embedder(embedder_name):
    """
    Instantiate an embedder from the embedders package.

    Args:
        embedder_name: Selected embedder name ('sbert', 'e5', or 'm3').

    Returns:
        Configured embedder instance.
    """
    return create_embedder(embedder_name)


def retrieve_top_k(query, retriever, k=4):
    """
    Retrieve top-k relevant chunks for a query using the active retriever.

    Args:
        query: User query string.
        retriever: Indexed retriever instance.
        k: Number of top chunks to retrieve.

    Returns:
        List of normalized chunk dictionaries ready for the LLM prompt and UI display.
    """
    raw_hits = retriever.retrieve(query, top_k=k)
    return _normalize_retrieved_chunks(raw_hits)


def _render_retrieved_chunks(chunks, setup_label=None):
    """
    Render retrieved chunks inside an expander for inspection and evaluation.

    Args:
        chunks: List of normalized chunk dictionaries.
        setup_label: Optional string describing active chunker/embedder/retriever.

    Returns:
        None.
    """
    header = f"Retrieved chunks ({len(chunks)})"
    if setup_label:
        header = f"{header} — {setup_label}"

    with st.expander(header, expanded=False):
        if not chunks:
            st.caption("No chunks retrieved.")
            return

        for idx, chunk in enumerate(chunks, start=1):
            source = chunk.get("source", "unknown")
            score = chunk.get("score")
            score_suffix = f" | score: {score:.4f}" if isinstance(score, (int, float)) else ""
            st.markdown(f"**#{idx} — `{source}`{score_suffix}**")
            st.text(chunk.get("content", ""))
            if idx < len(chunks):
                st.divider()


@st.cache_resource
def _get_llm_client(model):
    """
    Create and cache an LLMClient instance for the selected Ollama model.

    Args:
        model: Ollama model name.

    Returns:
        Configured LLMClient instance.
    """
    return LLMClient(model=model, think=False)


@st.cache_resource
def init_rag(
    strategy="recursive",
    embedder_name="sbert",
    retriever_name="hybrid",
    model=DEFAULT_OLLAMA_MODEL,
    max_words=200,
    overlap=30,
):
    """
    Load the first MAX_FILES documents, chunk them with the selected chunker,
    initialize the chosen embedder, and build the selected retriever index.

    Args:
        strategy: Chunking strategy name.
        embedder_name: Embedder model identifier.
        retriever_name: Retriever architecture identifier.
        model: Ollama model name (used when proposition chunking is selected).
        max_words: Maximum words per chunk.
        overlap: Word overlap between consecutive chunks.

    Returns:
        Tuple of (retriever, all_chunks).
    """
    raw_docs = load_files(DATA_DIR, max_files=MAX_FILES)
    if not raw_docs:
        return None, []

    chunker_kwargs = {"max_words": max_words, "overlap": overlap}
    if strategy == "proposition":
        chunker_kwargs["llm"] = _get_llm_client(model)

    chunker = create_chunker(strategy, **chunker_kwargs)
    all_chunks = chunker.chunk_documents(raw_docs)
    if not all_chunks:
        return None, []

    embedder = _build_embedder(embedder_name)
    retriever = create_retriever(retriever_name, embedder=embedder)
    retriever.index(all_chunks)
    return retriever, all_chunks


st.set_page_config(page_title="RAG Chat", layout="wide")
st.title("Local AI assistant")
st.markdown(f"Query your local documents (first {MAX_FILES} files)")

with st.sidebar:
    selected_strategy = st.selectbox(
        "Chunking strategy",
        CHUNK_STRATEGIES,
        index=CHUNK_STRATEGIES.index("recursive"),
    )
    selected_embedder = st.selectbox(
        "Embedder",
        EMBEDDER_OPTIONS,
        index=EMBEDDER_OPTIONS.index("sbert"),
    )
    selected_retriever = st.selectbox(
        "Retriever",
        RETRIEVER_OPTIONS,
        index=RETRIEVER_OPTIONS.index("hybrid"),
    )
    selected_model = st.text_input("Ollama model", value=DEFAULT_OLLAMA_MODEL)

active_setup_label = f"{selected_strategy} / {selected_embedder} / {selected_retriever}"

with st.spinner(f"Building index ({active_setup_label})..."):
    retriever, all_chunks = init_rag(
        strategy=selected_strategy,
        embedder_name=selected_embedder,
        retriever_name=selected_retriever,
        model=selected_model,
    )

if not retriever or not all_chunks:
    st.error(f"No supported documents found in {DATA_DIR}. Try putting files inside and reload.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "chunks" in message:
            _render_retrieved_chunks(message["chunks"], message.get("setup"))

user_query = st.chat_input("Ask something about your documents")
if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    with st.chat_message("assistant"):
        with st.spinner("Searching for answers in the documents..."):
            top_results = retrieve_top_k(user_query, retriever, k=7)
            context_text = "\n\n".join(
                f"Source: {chunk['source']}\n{chunk['content']}" for chunk in top_results
            )
            prompt_text = f"Context:\n{context_text}\n\nUser Question: {user_query}"
            llm_client = _get_llm_client(selected_model)
            try:
                answer = llm_client.generate(
                    prompt=prompt_text,
                    system=RAG_SYSTEM_PROMPT,
                    temperature=0.1,
                )
            except LLMError as exc:
                answer = f"Could not connect to Ollama or generate response: {exc}"

            st.markdown(answer)
            _render_retrieved_chunks(top_results, active_setup_label)
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "chunks": top_results,
                    "setup": active_setup_label,
                }
            )