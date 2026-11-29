import time
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Grimoire AI backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DOCS = {}     # docId -> {"title": str, "chunks": list}
MASTERY = {}  # (docId, topic) -> {"attempts": int, "correct": int, "wrong": int}

FAKE_ITEMS = [
    {
        "topic": "Sample: Basics",
        "question": "Which data structure works on a first-in, first-out basis?",
        "options": ["Stack", "Queue", "Tree", "Graph"],
        "answer": "Queue",
        "explanation": "A queue removes the oldest item first (FIFO).",
    },
    {
        "topic": "Sample: Basics",
        "question": "Which data structure works on a last-in, first-out basis?",
        "options": ["Queue", "Array", "Stack", "Heap"],
        "answer": "Stack",
        "explanation": "A stack removes the newest item first (LIFO).",
    },
    {
        "topic": "Sample: Networks",
        "question": "Which protocol is used to load web pages securely?",
        "options": ["FTP", "SMTP", "HTTPS", "SSH"],
        "answer": "HTTPS",
        "explanation": "HTTPS is HTTP over TLS encryption.",
    },
]


class GeneratePayload(BaseModel):
    docId: str
    mode: str = "quiz"


class AnswerPayload(BaseModel):
    docId: str
    topic: str
    correct: bool


def compute_status(attempts: int, correct: int):
    accuracy = round(correct / attempts * 100) if attempts else 0
    if accuracy < 50:
        return accuracy, "cursed"
    if accuracy >= 80 and attempts >= 2:
        return accuracy, "purified"
    return accuracy, "haunted"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    await file.read()  # real PDF extraction comes in Task 2
    doc_id = f"doc-{int(time.time())}-{uuid.uuid4().hex[:5]}"
    name = file.filename or "Lecture"
    title = name.rsplit(".", 1)[0]
    DOCS[doc_id] = {"title": title, "chunks": []}
    return {"docId": doc_id, "title": title, "wordCount": 0, "pageCount": 1}


@app.post("/generate")
def generate(payload: GeneratePayload):
    if payload.docId not in DOCS:
        raise HTTPException(status_code=404, detail="Unknown docId")
    items = []
    for item in FAKE_ITEMS:
        copy = dict(item)
        if payload.mode != "quiz":
            copy["options"] = []
        items.append(copy)
    return items


@app.post("/answer")
def answer(payload: AnswerPayload):
    key = (payload.docId, payload.topic)
    rec = MASTERY.setdefault(key, {"attempts": 0, "correct": 0, "wrong": 0})
    rec["attempts"] += 1
    if payload.correct:
        rec["correct"] += 1
    else:
        rec["wrong"] += 1
    accuracy, status = compute_status(rec["attempts"], rec["correct"])
    return {
        "topic": payload.topic,
        "attempts": rec["attempts"],
        "correct": rec["correct"],
        "wrong": rec["wrong"],
        "accuracy": accuracy,
        "status": status,
    }