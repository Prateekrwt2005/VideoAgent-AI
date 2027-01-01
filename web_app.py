"""Local VideoAgent web interface. Place next to main.py in the existing project."""
import os
import uuid
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarize import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.vector_store import get_embeddings
from core.rag_engine import create_rag_chain, ask_question
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE = Path(__file__).resolve().parent
UPLOADS = BASE / "web_uploads"
app = FastAPI(title="VideoAgent")
jobs = {}
chains = {}
lock = Lock()
executor = ThreadPoolExecutor(max_workers=1)

def update(job_id, **fields):
    with lock:
        jobs[job_id].update(fields)

def process(job_id, source, language, uploaded=None):
    try:
        update(job_id, status="processing", stage="Preparing audio", progress=10)
        chunks = process_input(source)
        update(job_id, stage="Transcribing with Whisper", progress=25)
        transcript = transcribe_all(chunks, translate=(language == "translate"))
        if not transcript.strip():
            raise ValueError("No speech was found in the audio.")
        update(job_id, stage="Generating AI insights", progress=55)
        title = generate_title(transcript)
        summary = summarize(transcript)
        actions = extract_action_items(transcript)
        decisions = extract_key_decisions(transcript)
        questions = extract_questions(transcript)
        update(job_id, stage="Indexing transcript", progress=80)
        # Isolate each analysis: never append to the shared CLI collection.
        documents = [Document(page_content=t) for t in
                     RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=120).split_text(transcript)]
        store = Chroma.from_documents(documents, get_embeddings(), collection_name="video_" + job_id)
        chain = create_rag_chain(store)
        with lock:
            chains[job_id] = chain
        update(job_id, status="complete", progress=100, stage="Ready",
               title=title, summary=summary, action_items=actions,
               key_decisions=decisions, open_questions=questions, transcript=transcript)
    except Exception as exc:
        message = str(exc)
        for name in ("GROQ_API_KEY", "MISTRAL_API_KEY", "HF_TOKEN"):
            secret = os.getenv(name)
            if secret:
                message = message.replace(secret, "[redacted]")
        update(job_id, status="error", stage="Analysis failed", error=message[:700])
    finally:
        if uploaded:
            shutil.rmtree(uploaded.parent, ignore_errors=True)

@app.post("/api/jobs")
def create_job(url: str = Form(""), language: str = Form("auto"), file: UploadFile | None = File(None)):
    if language not in ("auto", "translate"):
        raise HTTPException(400, "Invalid language option.")
    if not url.strip() and not file:
        raise HTTPException(400, "Enter a video URL or choose a file.")
    if url.strip() and file:
        raise HTTPException(400, "Choose one input.")
    job_id = uuid.uuid4().hex
    uploaded = None
    if file:
        name = Path(file.filename or "audio.wav").name
        if Path(name).suffix.lower() not in {".mp4", ".mkv", ".webm", ".mov", ".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"}:
            raise HTTPException(400, "Unsupported audio or video type.")
        uploaded = UPLOADS / job_id / name
        uploaded.parent.mkdir(parents=True, exist_ok=True)
        total = 0
        try:
            with uploaded.open("wb") as dest:
                while data := file.file.read(1024 * 1024):
                    total += len(data)
                    if total > 500 * 1024 * 1024:
                        raise HTTPException(413, "Files must be under 500 MB.")
                    dest.write(data)
        except Exception:
            shutil.rmtree(uploaded.parent, ignore_errors=True)
            raise
        source = str(uploaded)
        label = name
    else:
        source = url.strip()
        from urllib.parse import urlparse
        parsed = urlparse(source)
        if parsed.scheme not in ("https", "http") or parsed.hostname not in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"):
            raise HTTPException(400, "Enter a valid YouTube URL.")
        label = source
    job = {"id": job_id, "source": label, "title": label, "status": "queued",
           "stage": "Queued", "progress": 0, "messages": []}
    with lock:
        jobs[job_id] = job
    executor.submit(process, job_id, source, language, uploaded)
    return {"id": job_id}

@app.get("/api/jobs")
def list_jobs():
    with lock:
        return [{k: v for k, v in j.items() if k in ("id", "title", "source", "status", "progress", "stage")} for j in reversed(list(jobs.values()))]

@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    with lock:
        if job_id not in jobs:
            raise HTTPException(404, "Analysis not found.")
        return dict(jobs[job_id])

class Question(BaseModel):
    question: str

@app.post("/api/jobs/{job_id}/chat")
def chat(job_id: str, body: Question):
    question = body.question.strip()
    if not question or len(question) > 2000:
        raise HTTPException(400, "Enter a question up to 2000 characters.")
    with lock:
        chain = chains.get(job_id)
    if chain is None:
        raise HTTPException(409, "Analysis is not ready.")
    try:
        answer = ask_question(chain, question)
    except Exception:
        raise HTTPException(502, "The AI request failed. Check your Groq API key and rate limits.")
    with lock:
        jobs[job_id]["messages"].extend([{"role":"user","text":question},{"role":"assistant","text":answer}])
    return {"answer": answer}

app.mount("/", StaticFiles(directory=BASE / "web", html=True), name="web")
