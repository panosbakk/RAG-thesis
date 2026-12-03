from .transformer_embedder import TransformerEmbedder


class E5Embedder(TransformerEmbedder):
    """
    E5 - "Text Embeddings by Weakly-Supervised Contrastive Pre-training"
    (Wang et al., 2022).

    E5 is a BERT-style encoder trained contrastively on ~270M text pairs (CCPairs)
    with in-batch negatives and a temperature of 0.01, then fine-tuned on a little
    labeled data (NLI, MS-MARCO, NQ). The embedding of a text is the AVERAGE of
    the vectors of its tokens (section 4.1), L2-normalized.

    IMPORTANT - the prefixes. One shared encoder embeds both sides, and the
    symmetry is broken by two prefixes (section 4.1). Without them the quality
    drops, so this class adds them for you:
        embed_queries()   -> "query: " + text
        embed_documents() -> "passage: " + text
    For symmetric tasks (e.g. finding duplicate questions) the paper uses
    "query: " on BOTH sides, so call embed_queries() for both sides then.

    IMPORTANT - the scores. Because of the 0.01 temperature, cosine scores of E5
    are squeezed into a narrow high range (roughly 0.7 to 1.0). The absolute value
    means little (the paper says so too); only use the RANKING, and do not set a
    similarity threshold like 0.5.

    Checkpoints (same method, same prefixes):
        intfloat/e5-base                    default; English (the paper's E5-base)
        intfloat/e5-small, intfloat/e5-large  smaller / larger English versions
        intfloat/multilingual-e5-base       multilingual (includes Greek): use this for Greek text

    Example:
        embedder = E5Embedder()
        docs = embedder.embed_documents(chunk_texts)
        query = embedder.embed_queries(["How is adaptation financed?"])
        ranking = (query @ docs.T)[0].argsort()[::-1]
    """

    label = "E5"
    default_model = "intfloat/e5-base"
    default_pooling = "mean"
    default_max_length = 512
    default_batch_size = 32
    query_prefix = "query: "
    document_prefix = "passage: "