from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rag import answer_question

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

@app.get("/")
def health():
    return {"status": "running"}