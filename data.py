import os
import docx
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from nltk.tokenize import sent_tokenize
import nltk
import pdfplumber
from ollama._client import Client

# -------------------------
# Ensure NLTK resources
# -------------------------
for pkg in ["punkt"]:
    try:
        nltk.data.find(f"tokenizers/{pkg}")
    except LookupError:
        nltk.download(pkg)

# -------------------------
# Load files
# -------------------------
def load_txt(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    sentences = []
    for line in lines:
        if line.strip():
            sentences.extend(sent_tokenize(line.strip()))

    return sentences

def load_files(file_path):
    return load_txt(file_path)

# -------------------------
# FAISS Setup
# -------------------------
index = None
chunks = []

# 🔥 Better embedding model
embedding_model = SentenceTransformer("BAAI/bge-base-en-v1.5")
embedding_dim = embedding_model.get_sentence_embedding_dimension()

# -------------------------
# INIT FAISS
# -------------------------
def init_faiss(index_file="college_index.faiss", chunk_file="Dataset/faiss_output_clean.txt"):
    global index, chunks

    if not os.path.exists(index_file):
        print("⚡ Building FAISS index...")

        chunks = load_files(chunk_file)
        print(f"✅ Loaded {len(chunks)} chunks")

        embeddings = embedding_model.encode(
            chunks,
            normalize_embeddings=True
        ).astype("float32")

        # 🔥 Use cosine similarity
        index = faiss.IndexFlatIP(embedding_dim)
        index.add(embeddings)

        faiss.write_index(index, index_file)
        print("✅ FAISS index created")

    else:
        print("⚡ Loading existing FAISS index...")

        index = faiss.read_index(index_file)

        with open(chunk_file, "r", encoding="utf-8") as f:
            chunks = [line.strip() for line in f if line.strip()]

        print(f"✅ Loaded {len(chunks)} chunks")

# -------------------------
# Improve Query
# -------------------------
def enhance_query(query):
    return query + " college admission fees courses hostel placement"

# -------------------------
# FAISS Query
# -------------------------
def query_faiss(query, k=5):
    global index, chunks

    query = enhance_query(query)

    query_vector = embedding_model.encode(
        [query],
        normalize_embeddings=True
    ).astype("float32")

    scores, indices = index.search(query_vector, k)

    results = []
    for i in indices[0]:
        if i < len(chunks):
            text = chunks[i]
            if text not in results:
                results.append(text)

    return results, scores[0]

# -------------------------
# Prompt
# -------------------------
def generate_prompt(user_query, retrieved_chunks):
    context = "\n".join(retrieved_chunks)

    return f"""
You are a helpful college assistant.

Answer clearly using the context below.
If exact answer is not found, give the closest helpful answer.
Use only the data that i have provided in the file named faiss_output_clean.txt.

Context:
{context}

Question: {user_query}

Answer:
"""

# -------------------------
# Ollama Client
# -------------------------
client = Client()

# -------------------------
# Final Response
# -------------------------
def get_response(user_query, k=3):
    retrieved_chunks, scores = query_faiss(user_query, k)

    print("\nUSER:", user_query)
    print("RETRIEVED:", retrieved_chunks)

    # ✅ If nothing found
    if not retrieved_chunks:
        return "Sorry, I couldn't find relevant information."

    # ✅ Return best match directly (NO LLM)
    return retrieved_chunks[0]