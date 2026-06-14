from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
from groq import Groq

# -------------------------------
# 🔐 SET YOUR GROQ API KEY
# -------------------------------
import os
client = Groq(api_key=os.getenv("GROQ_API_KEY", "your_api_key_here"))


# -------------------------------
# 📄 LOAD PDF
# -------------------------------
def load_pdf(file_path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        content = page.extract_text()
        if content:
            text += content + "\n"
    return text


# -------------------------------
# ✂️ SMART CHUNKING (WITH OVERLAP)
# -------------------------------
def chunk_text(text, chunk_size=500, overlap=100):
    chunks = []
    for i in range(0, len(text), chunk_size - overlap):
        chunk = text[i:i+chunk_size]
        if len(chunk.strip()) > 50:  # ignore tiny chunks
            chunks.append(chunk)
    return chunks


# -------------------------------
# 🧠 EMBEDDINGS
# -------------------------------
print("🧠 Loading embedding model...")
embed_model = SentenceTransformer('all-MiniLM-L6-v2')


def embed_chunks(chunks):
    return embed_model.encode(chunks)


# -------------------------------
# 📦 FAISS INDEX
# -------------------------------
def create_faiss_index(embeddings):
    dim = len(embeddings[0])
    index = faiss.IndexFlatL2(dim)
    index.add(np.array(embeddings))
    return index


# -------------------------------
# 🔍 RETRIEVE TOP CHUNKS
# -------------------------------
def retrieve(query, index, chunks, k=5):
    query_embedding = embed_model.encode([query])
    distances, indices = index.search(np.array(query_embedding), k)

    print("\n🔎 Top retrieved chunks:\n")
    retrieved_chunks = []
    for i, idx in enumerate(indices[0]):
        print(f"--- Chunk {i+1} (distance={distances[0][i]:.4f}) ---")
        print(chunks[idx][:300], "\n")  # preview first 300 chars
        retrieved_chunks.append(chunks[idx])

    return retrieved_chunks


# -------------------------------
# 🤖 GENERATE ANSWER (GROQ)
# -------------------------------
def generate_answer(context, query):
    response = client.chat.completions.create(
        model="llama3-8b-8192",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant.\n"
                    "Answer ONLY from the given context.\n"
                    "If the answer is not present, say 'Not found'.\n"
                    "Be clear and structured."
                )
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {query}"
            }
        ]
    )
    return response.choices[0].message.content


# -------------------------------
# 🚀 MAIN PIPELINE
# -------------------------------
if __name__ == "__main__":
    file_path = "BTechCSE-AI.pdf"  

    print("📄 Loading PDF...")
    text = load_pdf(file_path)

    print("✂️ Chunking text...")
    chunks = chunk_text(text)
    print(f"✅ Total chunks created: {len(chunks)}")

    print("🧠 Creating embeddings...")
    embeddings = embed_chunks(chunks)

    print("📦 Creating FAISS index...")
    index = create_faiss_index(embeddings)

    print("\n🚀 RAG system ready! Ask questions.\n")

    while True:
        query = input("❓ Ask a question (or type 'exit'): ")

        if query.lower() == "exit":
            break

        retrieved_chunks = retrieve(query, index, chunks)

        context = "\n\n".join(retrieved_chunks)

        answer = generate_answer(context, query)

        print("\n🤖 Answer:\n")
        print(answer)