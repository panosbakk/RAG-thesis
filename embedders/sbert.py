from .transformer_embedder import TransformerEmbedder


class SBERTEmbedder(TransformerEmbedder):
    """
    Sentence-BERT (Reimers & Gurevych, 2019).

    SBERT adds a pooling operation on top of the output of BERT / RoBERTa to get
    one fixed-size vector per sentence. During fine-tuning two copies of the
    network with tied weights (a "siamese" network) are trained on sentence pairs,
    so that the vectors of similar sentences end up close together; at inference
    time each sentence goes through the network ONCE and the vectors are compared
    with cosine similarity. That is why finding the most similar pair among 10,000
    sentences takes seconds instead of the 65 hours a BERT cross-encoder needs.

    The paper's three pooling strategies are available: "mean" (the default and
    the best in the paper), "cls" and "max". Use the pooling the checkpoint was
    trained with (the model card says which).

    No prefix is added to queries or documents.

    Checkpoints that work (any sentence-transformers model that is just
    "transformer + pooling [+ normalize]"):
        sentence-transformers/all-MiniLM-L6-v2                      default, small and fast, English
        sentence-transformers/all-mpnet-base-v2                     English, higher quality
        sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 multilingual (includes Greek)
        sentence-transformers/bert-base-nli-mean-tokens             the original SBERT-NLI-base of the paper

    Example:
        embedder = SBERTEmbedder()
        vectors = embedder.embed_documents(["Adaptation needs funding.", "Floods damage buildings."])
    """

    label = "SBERT"
    default_model = "sentence-transformers/all-MiniLM-L6-v2"
    default_pooling = "mean"
    default_max_length = 256  # this checkpoint was trained on short texts; longer ones are truncated
    default_batch_size = 32