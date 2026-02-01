import os
import traceback
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from rag.pdf_to_text import pdf_to_text
from rag.chunking import chunk_text
from rag.embed_store import build_and_save_index, load_index
from rag.rag_answer import retrieve, generate_answer

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

PDF_PATH = DATA_DIR / "knowledge.pdf"
INDEX_PATH = DATA_DIR / "index.faiss"
META_PATH = DATA_DIR / "chunks.json"

index = None
chunks = None


class ChatIn(BaseModel):
    message: str


def ingest_pdf(pdf_path: Path):
    global index, chunks

    text = pdf_to_text(str(pdf_path))
    chunks = chunk_text(text)

    build_and_save_index(chunks, str(INDEX_PATH), str(META_PATH))
    index, chunks = load_index(str(INDEX_PATH), str(META_PATH))


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    
    global index, chunks

    filename = (file.filename or "").lower()
    if not filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file (.pdf).")

    try:
        content = await file.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Empty file.")
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File too large (max 10MB).")

        PDF_PATH.write_bytes(content)
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to save PDF: {e}")

    try:
        ingest_pdf(PDF_PATH)
        return {"status": "ok", "message": "PDF uploaded and ingested", "chunks": len(chunks)}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Ingest failed: {e}")


@app.post("/ingest")
def ingest():
    """Manual ingest if you already placed knowledge.pdf in backend/data/."""
    try:
        if not PDF_PATH.exists():
            raise HTTPException(status_code=400, detail="knowledge.pdf not found. Upload first.")
        ingest_pdf(PDF_PATH)
        return {"status": "ok", "chunks": len(chunks)}
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat")
def chat(payload: ChatIn):
    global index, chunks

    try:
        # If no knowledge base, just chat without RAG
        if index is None or chunks is None:
            if INDEX_PATH.exists() and META_PATH.exists():
                index, chunks = load_index(str(INDEX_PATH), str(META_PATH))
        
        # If still no knowledge base, use general chat
        if index is None or chunks is None:
            answer = generate_answer(payload.message, [])
            return {"answer": answer}

        hits = retrieve(payload.message, index, chunks, k=4)
        answer = generate_answer(payload.message, hits)
        return {"answer": answer}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
