# University Policy & Document Assistant

A Retrieval-Augmented Generation (RAG) web app that answers questions about college documents such as the academic calendar and student handbook. The entire pipeline runs **fully offline on a laptop**: the embedding model, the vector database and the language model all run locally, with no API keys, no cloud costs and no data leaving the machine.

## Problem

Students and staff lose time searching long PDFs for a single rule (revaluation window, result dates, attendance policy). General chatbots do not know a college's own rules, and sending internal documents to an outside service is not always acceptable. This project answers questions **from the college's own documents**, shows which file the answer came from, and says "I don't know" when the documents do not contain the answer.

## Features

- Chat interface for asking questions about the uploaded documents
- Upload PDFs from the browser; they are extracted, chunked, embedded and indexed automatically
- Source file and response time shown under every answer
- Runs completely offline using a local LLM (Ollama)
- Grounded answers: the prompt instructs the model to answer only from the retrieved context and to say it does not know otherwise
- Optional cloud LLM backend (Groq) is implemented in the code and can be enabled with an API key

## Architecture

```mermaid
flowchart LR
    subgraph Ingestion
        A[PDF upload] --> B[Text extraction<br/>PyMuPDF]
        B --> C[Chunking<br/>120 words, 60 overlap]
        C --> D[Embeddings<br/>nomic-embed-text via Ollama]
        D --> E[(ChromaDB<br/>vector store)]
    end

    subgraph Query
        F[Next.js chat UI] -->|POST /ask| G[FastAPI backend]
        G --> H[Embed question]
        H --> I[Top-8 similarity search]
        E --> I
        I --> J[Build prompt:<br/>question + retrieved chunks]
        J --> L[Ollama<br/>llama3.2]
        L --> N[Answer + sources]
        N --> F
    end

    F -->|POST /upload| G
    G --> B
```

**How a question is answered:** the question is embedded with the same model used for the documents, the 8 most similar chunks are retrieved from ChromaDB, the chunks and the question are placed into a prompt, and the local LLM writes an answer using only that context.

## Tech stack

| Layer | Tool |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS |
| Backend API | FastAPI, Uvicorn |
| PDF extraction | PyMuPDF |
| Embeddings | `nomic-embed-text` (via Ollama) |
| Vector database | ChromaDB (local, persistent) |
| Language model | Ollama, `llama3.2` (runs locally) |
| Optional cloud backend | Groq API (not used in the reported experiments) |

## Project structure

```
university-rag-assistant/
├── backend/
│   ├── data/            # PDFs (uploaded files are saved here)
│   ├── ingest.py        # extract, chunk, embed, store
│   ├── rag.py           # retrieval + prompt + generation
│   ├── main.py          # FastAPI app: /ask, /upload, /documents
│   ├── requirements.txt
│   └── .env             # optional GROQ_API_KEY (not committed)
└── frontend/            # Next.js chat UI
```

## Setup

**Prerequisites:** Python 3.10+, Node.js, [Ollama](https://ollama.com), Git.

```bash
# 1. Download the local models
ollama pull llama3.2
ollama pull nomic-embed-text

# 2. Backend
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
# Put a PDF in backend/data/, then index it:
python ingest.py
uvicorn main:app --reload      # runs on http://localhost:8000

# 3. Frontend (in a new terminal)
cd frontend
npm install
npm run dev                    # runs on http://localhost:3000
```

Open http://localhost:3000, keep **Local (Ollama)** selected, and ask a question. Additional PDFs can be added with the **Upload PDF** button.

**Optional cloud mode:** create `backend/.env` containing `GROQ_API_KEY=your_key` and restart the backend. Without a key, only Local mode works.

## Experiment: chunking strategy

The same question, *"When are semester results usually declared?"*, was tested with different chunk settings on the 149-page handbook. The correct answer (handbook, p. 58) is *about 20 working days after the conclusion of the last examination*.

| Chunk size / overlap | Chunks retrieved | Outcome |
|---|---|---|
| 500 words / 50 | 3 | "I don't know". The short relevant section was diluted inside a large chunk |
| 150 words / 30 | 5 | Wrong answer. It reported when exams are held (Oct-Nov / Apr-May) instead of when results are declared |
| 120 words / 60 | 8 | Correct. The chunk containing "20 working days" ranked #1 |

**Finding:** the correct sentence was being split across two chunks, and the overlap was too small to keep it whole. Raising the overlap to 50% of the chunk size fixed retrieval. A small debug script that prints the ranked chunks for a question was used to diagnose this.

## Evaluation

Questions were run through the full system (local model, handbook indexed with 120/60 chunking, top-8 retrieval). Results below are from actual runs.

| Question | Expected (from handbook) | Result |
|---|---|---|
| When are semester results usually declared? | About 20 working days after the last examination | **Correct** ("...usually declared after 20 working days of the conclusion of the last examination of the program") |
| `valuation and results` (keywords only, not a question) | Section on result declaration | **Failed**: answered "I don't know". Retrieval pulled unrelated chunks |
| CS department lecturers' names | Names listed in the handbook's faculty table | **Unreliable**: returned names, but one entry was labelled with another department, a symptom of table text being extracted line by line |

**Observations**

1. Retrieval quality was the main factor in answer quality, more than the language model. When the right chunk was retrieved, the local model answered accurately; when it was not, the model correctly declined or answered from the wrong section.
2. Full questions that use the document's wording retrieve much better than keyword fragments.
3. Prose sections (rules, procedures, timelines) work well; tabular sections do not.
4. The "I don't know" instruction worked as intended, preventing invented answers when context was missing.

## Limitations

- **Tables extract poorly.** PDF text extraction reads tables line by line, so columns get mixed (see the faculty-list result).
- **Scanned or image-only PDFs are not supported.** There is no OCR, so files without a text layer return an error on upload.
- **Retrieval is sensitive to phrasing.** Keyword-style queries retrieve worse than full questions.
- **Fixed-size chunking ignores document structure.** Chunks are cut by word count, not by headings, so a section can be split across chunks.
- **Local inference is slow on CPU.** Answers can take tens of seconds depending on hardware; a smaller model trades answer quality for speed.
- **No document filtering.** Retrieval searches all uploaded documents together.
- **Single-turn only.** There is no conversation memory, so follow-up questions need to be self-contained.

## Future work

- **Table-aware extraction** (e.g. pdfplumber or layout-aware parsing) so structured sections like faculty lists stay intact
- **OCR** (e.g. Tesseract) to support scanned documents
- **Filter by document**: let the user choose which file to search (chunks already store their source)
- **Section-aware chunking** that splits on headings instead of word counts
- **Reranking** retrieved chunks before generation to reduce wrong-topic answers
- **Local vs cloud benchmark:** the Groq backend is already implemented; measuring latency and answer quality against the local model on a fixed question set
- **Conversation memory** for follow-up questions
- **Streaming responses** so the answer appears as it is generated
- Support for DOCX and web pages as sources

## License

For academic use.
