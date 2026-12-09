import os
import chromadb
import ollama
import fitz  # pymupdf

DATA_DIR = "data"
CHUNK_SIZE = 120      # words per chunk
CHUNK_OVERLAP = 60

def load_pdf_text(filepath):
    doc = fitz.open(filepath)
    text = ""
    for page in doc:
        text += page.get_text() + "\n"
    doc.close()
    return text

def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        start += chunk_size - overlap
    return chunks

def ingest_file(filepath, collection):
    """Chunk, embed and store one PDF. Returns the number of chunks stored."""
    filename = os.path.basename(filepath)

    # Remove older chunks of the same file so re-uploads don't create duplicates
    collection.delete(where={"source": filename})

    text = load_pdf_text(filepath)
    chunks = [c for c in chunk_text(text) if c.strip()]

    for i, chunk in enumerate(chunks):
        embedding = ollama.embeddings(model="nomic-embed-text", prompt=chunk)["embedding"]
        collection.add(
            embeddings=[embedding],
            documents=[chunk],
            metadatas=[{"source": filename}],
            ids=[f"{filename}_{i}"],
        )
        if (i + 1) % 20 == 0:
            print(f"  {filename}: stored {i + 1} chunks...")
    return len(chunks)

def main():
    client = chromadb.PersistentClient(path="./chroma_db")
    try:
        client.delete_collection("university_docs")
    except Exception:
        pass
    collection = client.get_or_create_collection("university_docs")

    total = 0
    for filename in os.listdir(DATA_DIR):
        if filename.lower().endswith(".pdf"):
            print(f"Processing {filename}...")
            total += ingest_file(os.path.join(DATA_DIR, filename), collection)
    print(f"Done. Stored {total} chunks total.")

if __name__ == "__main__":
    main()