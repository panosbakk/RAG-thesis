from collections import Counter
import numpy as np
import ollama
import streamlit as st

from chunkers.strategies import CHUNK_STRATEGIES, DEFAULT_OLLAMA_MODEL, chunk_text, tokenize
from loaders import load_files

DATA_DIR = "./DATA"  


# Step 1: Scratch vector space & embeddings (TF-IDF Vectorizer)
class ScratchVectorizer:
    def __init__(self):
        self.vocabulary = {}
        self.vocab_list = []
        self.idf = None
        self.N = 0

    def fit(self, corpus_chunks):
        vocab_set = {word for chunk in corpus_chunks for word in chunk["tokens"]}
        self.vocab_list = sorted(vocab_set)
        self.vocabulary = {word: idx for idx, word in enumerate(self.vocab_list)}
        vocab_size = len(self.vocab_list)

        self.N = len(corpus_chunks)
        df = np.zeros(vocab_size, dtype=np.float32)
        for chunk in corpus_chunks:
            for word in set(chunk["tokens"]):
                if word in self.vocabulary:
                    df[self.vocabulary[word]] += 1.0

        self.idf = np.log((self.N + 1.0) / (df + 1.0)) + 1.0
        print(f"\n[Vectorizer Built] Vocabulary size: {vocab_size} unique terms across {self.N} chunks.")

    def transform(self, text):
        words = tokenize(text)
        word_counts = Counter(words)
        vector = np.zeros(len(self.vocab_list), dtype=np.float32)
        total_words = len(words) if words else 1
        for word, count in word_counts.items():
            if word in self.vocabulary:
                idx = self.vocabulary[word]
                tf = count / total_words
                vector[idx] = tf * self.idf[idx]
        return vector


# Step 2: Cosine similarity & Retrieval engine
def cosine_similarity(v1, v2):
    dot_product = np.dot(v1, v2)
    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(dot_product / (norm1 * norm2))


def retrieve_top_k(query, vectorizer, chunk_embeddings, chunks, k=4):
    query_vector = vectorizer.transform(query)
    similarities = []
    for idx, chunk_emb in enumerate(chunk_embeddings):
        sim = cosine_similarity(query_vector, chunk_emb)
        similarities.append((sim, idx))
    similarities.sort(key=lambda x: x[0], reverse=True)

    return [
        {
            "score": sim,
            "source": chunks[idx]["source"],
            "content": chunks[idx]["content"],
        }
        for sim, idx in similarities[:k]
    ]


# Step 3: Local LLM via Ollama
def ask_llm(query, retrieved_chunks, model=DEFAULT_OLLAMA_MODEL):
    context_text = "\n\n".join(
        f"Source: {chunk['source']}\n{chunk['content']}" for chunk in retrieved_chunks
    )

    try:
        response = ollama.chat(
            model=model,
            think=False,
            options={"temperature": 0.1},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a precise research assistant. Answer the user's question using ONLY "
                        "the provided context below. If the answer cannot be found in the context, state "
                        "'I cannot find the answer in the provided documents.'"
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context_text}\n\nUser Question: {query}",
                },
            ],
        )
        return response["message"]["content"]
    except Exception as e:
        return f"Could not connect to Ollama or generate response: {e}"


# Step 4: Index initialization & Streamlit UI
@st.cache_resource
def init_rag(strategy="recursive", model=DEFAULT_OLLAMA_MODEL, max_words=80, overlap=15):
    raw_docs = load_files(DATA_DIR, recursive=True)
    if not raw_docs:
        return None, None, []
    total = len(raw_docs)
    all_chunks = []
    for idx, doc in enumerate(raw_docs, start=1):
        print(f"Chunking document {idx}/{total}: {doc['source']}", flush=True)
        all_chunks.extend(
            chunk_text(
                doc["text"],
                doc["source"],
                max_words=max_words,
                overlap=overlap,
                strategy=strategy,
                model=model,
            )
        )

    if not all_chunks:
        return None, None, []

    vectorizer = ScratchVectorizer()
    vectorizer.fit(all_chunks)
    chunk_embeddings = np.array([vectorizer.transform(chunk["content"]) for chunk in all_chunks])
    return vectorizer, chunk_embeddings, all_chunks


st.set_page_config(page_title="RAG Chat", layout="wide")
st.title("Local AI assistant")
st.markdown("Query your local documents")

with st.sidebar:
    selected_strategy = st.selectbox(
        "Chunking strategy",
        CHUNK_STRATEGIES,
        index=CHUNK_STRATEGIES.index("recursive"),
    )
    selected_model = st.text_input("Ollama model", value=DEFAULT_OLLAMA_MODEL)

with st.spinner(f"Building index with '{selected_strategy}'..."):
    vectorizer, chunk_embeddings, all_chunks = init_rag(
        strategy=selected_strategy,
        model=selected_model,
    )

if not vectorizer or not all_chunks:
    st.error(f"No supported documents found in {DATA_DIR}. Try putting files inside and reload.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_query = st.chat_input("Ask something about your documents")
if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)
    with st.chat_message("assistant"):
        with st.spinner("Searching for answers in the documents..."):
            top_results = retrieve_top_k(user_query, vectorizer, chunk_embeddings, all_chunks, k=4)
            answer = ask_llm(user_query, top_results, model=selected_model)
            st.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})