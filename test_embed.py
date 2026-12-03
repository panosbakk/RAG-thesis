"""
Try an embedder on a few sentences: prints the ranking for two queries and some sanity checks.

Run from the project root (the first run downloads the model):
    python3 test_embedders.py sbert
    python3 test_embedders.py e5
    python3 test_embedders.py e5 --model intfloat/multilingual-e5-base      # for Greek text
    python3 test_embedders.py m3                                            # also shows the sparse / multi-vector scores
    python3 test_embedders.py sbert --pooling max --device cpu
"""

from __future__ import annotations  # lets `X | None` work on Python < 3.10

import argparse
import time

import numpy as np

from embedders import EMBEDDER_NAMES, M3Embedder, create_embedder

DOCUMENTS = [
    "Climate adaptation plans need secured funding from public budgets, climate funds or private investors.",
    "River floods damage buildings and infrastructure, and heavy rainfall is expected to become more frequent.",
    "Stakeholder engagement helps regional authorities build support for adaptation measures.",
    "The recipe calls for two eggs, a cup of flour and a pinch of salt.",
]
QUERIES = [
    "How can adaptation measures be financed?",
]


def show_ranking(query, scores):
    """Print the documents from the best to the worst match."""
    print(f"\nQuery: {query}")
    for rank, index in enumerate(np.argsort(-scores), start=1):
        print(f"  {rank}. {scores[index]:.4f}  {DOCUMENTS[index][:80]}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("embedder", choices=EMBEDDER_NAMES)
    parser.add_argument("--model", help="checkpoint name or local folder (default: the embedder's own)")
    parser.add_argument("--pooling", choices=["mean", "cls", "max"], help="override the pooling")
    parser.add_argument("--device", help="cuda, mps or cpu (default: the best available)")
    args = parser.parse_args()

    options = {k: v for k, v in {"model_name": args.model, "pooling": args.pooling, "device": args.device}.items() if v}
    started = time.time()
    embedder = create_embedder(args.embedder, **options)
    print(f"Loaded {embedder.label}: {embedder.model_name} on {embedder.device} "
          f"(pooling={embedder.pooling}, max_length={embedder.max_length}) in {time.time() - started:.1f} s")

    # 1. Embed and rank ------------------------------------------------------------------
    doc_vectors = embedder.embed_documents(DOCUMENTS)
    query_vectors = embedder.embed_queries(QUERIES)
    print(f"Document vectors: {doc_vectors.shape}, query vectors: {query_vectors.shape}")
    for query, scores in zip(QUERIES, query_vectors @ doc_vectors.T):
        show_ranking(query, scores)

    # 2. Sanity checks --------------------------------------------------------------------------
    one_by_one = np.vstack([embedder.embed_documents([text])[0] for text in DOCUMENTS])
    print("\nChecks")
    print(f"  vectors have length 1:                    {np.allclose(np.linalg.norm(doc_vectors, axis=1), 1.0, atol=1e-3)}")
    print(f"  same order and values in batch/one by one: {np.abs(doc_vectors - one_by_one).max():.2e} (max difference)")
    print(f"  empty input gives shape:                  {embedder.embed_documents([]).shape}")

    # 3. M3: dense + sparse + multi-vector -----------------------------------------------------------
    if isinstance(embedder, M3Embedder):
        docs = embedder.encode(DOCUMENTS)
        query = embedder.encode(QUERIES[0])[0]
        result = embedder.scores(query, docs)
        print(f"\nM3 scores for: {QUERIES[0]}")
        print(f"  {'dense':>8} {'sparse':>8} {'colbert':>8} {'hybrid':>8}")
        for i in np.argsort(-result["hybrid"]):
            print(f"  {result['dense'][i]:8.4f} {result['sparse'][i]:8.4f} {result['colbert'][i]:8.4f} "
                  f"{result['hybrid'][i]:8.4f}  {DOCUMENTS[i][:50]}")
        top = sorted(query.sparse.items(), key=lambda item: -item[1])[:6]
        print("  heaviest query tokens:", [(embedder.tokenizer.convert_ids_to_tokens(t), round(w, 3)) for t, w in top])
        print(f"  multi-vector shape of the query: {query.colbert.shape}")


if __name__ == "__main__":
    main()