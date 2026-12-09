import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rag import answer_question, collection
from ingest import ingest_file, DATA_DIR

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class QuestionRequest(BaseModel):
    question: str
    mode: str = "local"

@app.post("/ask")
def ask(request: QuestionRequest):
    answer, sources = answer_question(request.question, request.mode)
    return {"answer": answer, "sources": sorted(set(sources))}

@app.post("/upload")
def upload(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    os.makedirs(DATA_DIR, exist_ok=True)
    safe_name = os.path.basename(file.filename)
    path = os.path.join(DATA_DIR, safe_name)
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        n = ingest_file(path, collection)
    except Exception:
        raise HTTPException(status_code=422, detail="Could not read this PDF. It may be corrupted.")

    if n == 0:
        raise HTTPException(
            status_code=422,
            detail="No text found. Scanned or image-only PDFs are not supported.",
        )
    return {"filename": safe_name, "chunks": n}

@app.get("/documents")
def documents():
    data = collection.get(include=["metadatas"])
    return {"documents": sorted({m["source"] for m in data["metadatas"]})}

@app.get("/")
def health():
    return {"status": "running"}