"""Opt-in examples from guided interviews. No model updates happen here."""
from contextlib import contextmanager, closing
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time
import unicodedata
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field, StrictBool

router = APIRouter(prefix="/api/learning")
SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS examples (
    id TEXT PRIMARY KEY,
    submitted TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    consent_version TEXT NOT NULL,
    original TEXT NOT NULL,
    rating TEXT NOT NULL CHECK(rating IN ('helpful','incorrect')),
    issue TEXT NOT NULL,
    note TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','approved','rejected')),
    candidate TEXT, feedback TEXT, reviewed TEXT, fingerprint TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    CHECK(state != 'approved' OR
          (candidate IS NOT NULL AND feedback IS NOT NULL AND fingerprint IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS stages ON examples(state,submitted);
CREATE UNIQUE INDEX IF NOT EXISTS approved_answer ON examples(fingerprint) WHERE state='approved';
"""


def configured():
    return bool(os.getenv("SAMPHEAS_REVIEW_DB"))


@contextmanager
def connection():
    if not configured():
        raise HTTPException(503, "The review database is disabled.")
    path = Path(os.environ["SAMPHEAS_REVIEW_DB"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        yield db


def signing_key(db):
    row = db.execute("SELECT value FROM settings WHERE name='signing'").fetchone()
    if not row:
        db.execute("INSERT OR IGNORE INTO settings VALUES ('signing',?)", (secrets.token_hex(32),))
        row = db.execute("SELECT value FROM settings WHERE name='signing'").fetchone()
    return bytes.fromhex(row[0])


def signature(db, record):
    raw = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
    return hmac.digest(signing_key(db), raw, "sha256").hex()


def offer(question, answer, reply, role, checkpoint):
    # Signed snapshot stays with the candidate until explicitly submitted.
    example = dict(id=uuid4().hex, created=int(time.time()), question_id=question['question_id'],
                   family=question.get('scenario_family') or question['question_id'], category=question['category'],
                   role=role['khmer'], role_id=role['id'], question=question['question'],
                   candidate=answer, feedback=reply['feedback'], reference=question['answer'],
                   grader=reply['feedback_source'], transport=reply.get('feedback_transport'),
                   outcome=reply.get('technical_outcome',reply['status']),
                   checkpoint=checkpoint if reply['feedback_source']=='gemma' else None)
    with connection() as db:
        return {"example": example, "signature": signature(db,example)}


class Receipt(BaseModel):
    example: dict
    signature: str = Field(pattern=r"^[a-f0-9]{64}$")


class Submission(BaseModel):
    receipt: Receipt
    consent: StrictBool
    rating: Literal["helpful","incorrect"]
    issue: Literal["","repeated","wrong_credit","missed_error","irrelevant","other"] = ""
    note: str = Field(default="",max_length=1000)


def verified(db, receipt):
    ex = receipt.example
    if not hmac.compare_digest(signature(db,ex),receipt.signature):
        raise HTTPException(400,"This interview response could not be verified.")
    return ex


@router.post("/examples")
def submit(body: Submission):
    if not body.consent:
        raise HTTPException(422, "Permission is required to save this example.")
    with connection() as db:
        ex = verified(db,body.receipt)
        if time.time()-ex["created"] > 86400:
            raise HTTPException(410,"The one-day submission window has closed.")
        values = (ex['id'],json.dumps(ex,ensure_ascii=False),body.rating,body.issue,body.note.strip())
        db.execute("""INSERT INTO examples(id,original,rating,issue,note,consent_version)
                      VALUES(?,?,?,?,?,'local-review-v1') ON CONFLICT(id) DO NOTHING""",values)
        row = db.execute("SELECT rating,issue,note FROM examples WHERE id=?",(ex['id'],)).fetchone()
        if tuple(row)!=values[2:]:
            raise HTTPException(409,"This turn has already been shared.")
    return {"saved":True}


@router.post("/withdraw")
def withdraw(receipt: Receipt):
    with connection() as db:
        ex = verified(db,receipt)
        db.execute("DELETE FROM examples WHERE id=?", (ex['id'],))
    return {"removed":True}


def issue_code():
    # Only the local operator with container access can issue a review code.
    code = secrets.token_hex(8)
    value = json.dumps([sha256(code.encode()).hexdigest(),int(time.time())+3600])
    with connection() as db:
        db.execute("INSERT OR REPLACE INTO settings VALUES ('reviewer',?)",(value,))
    return code


def reviewer(x_review_code: str = Header(default="")):
    with connection() as db:
        code = db.execute("SELECT value FROM settings WHERE name='reviewer'").fetchone()
    if code:
        digest,expires = json.loads(code[0])
        if time.time()<expires and hmac.compare_digest(digest,sha256(x_review_code.encode()).hexdigest()):
            return
    raise HTTPException(403,"Enter a current reviewer code from Docker.")


admin = APIRouter(prefix="/review", dependencies=[Depends(reviewer)])


@admin.get("")
def queue(state: Literal["pending","approved","rejected"]="pending", offset: int=0):
    with connection() as db:
        counts = dict(pending=0,approved=0,rejected=0)
        counts.update(dict(db.execute("SELECT state,count(*) FROM examples GROUP BY state")))
        rows = db.execute("""SELECT * FROM examples WHERE state=? ORDER BY submitted DESC,rowid DESC
                            LIMIT 25 OFFSET ?""", (state,max(0,offset))).fetchall()
        return dict(counts=counts, items=[{**dict(row),"original":json.loads(row["original"])} for row in rows])


class Decision(BaseModel):
    version: int = Field(ge=1)
    state: Literal["approved","rejected","pending"]
    candidate: str = Field(default="",max_length=5000)
    feedback: str = Field(default="",max_length=6000)
    checked: StrictBool = False


def normalize(text):
    return ''.join(unicodedata.normalize('NFC',text).casefold().split()).replace('\u200b','')


@admin.post("/{example_id}")
def decide(example_id: str, body: Decision):
    with connection() as db:
        row = db.execute("SELECT * FROM examples WHERE id=?", (example_id,)).fetchone()
        if not row:
            raise HTTPException(404,"This example is no longer available.")
        original = json.loads(row["original"])
        candidate,feedback = body.candidate.strip(),body.feedback.strip()
        fingerprint = None
        if body.state == "approved":
            if not body.checked or not normalize(candidate) or not normalize(feedback):
                raise HTTPException(422,"Check the answer and feedback for accuracy and personal data.")
            if row["rating"] == "incorrect" and normalize(feedback)==normalize(original["feedback"]):
                raise HTTPException(422,"Correct the flagged feedback before approval.")
            fingerprint = sha256((original["question_id"]+"|"+normalize(candidate)).encode()).hexdigest()
        else:
            candidate,feedback = row["candidate"],row["feedback"]
        try:
            updated = db.execute("""UPDATE examples SET state=?,candidate=?,feedback=?,reviewed=CURRENT_TIMESTAMP,
                                    fingerprint=?,version=version+1 WHERE id=? AND version=?""",
                                 (body.state,candidate,feedback,fingerprint,example_id,body.version))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409,"That question and answer already have an approved example.") from exc
        if updated.rowcount != 1:
            raise HTTPException(409,"This example changed. Refresh the queue before reviewing it.")
    return {"state":body.state}


@admin.get("/export")
def export():
    with connection() as db:
        rows = db.execute("""SELECT id,original,candidate,feedback FROM examples
                             WHERE state='approved' AND consent_version='local-review-v1' ORDER BY id""")
        result = []
        for row in rows:
            ex = json.loads(row["original"])
            result.append(dict(id="REVIEW-"+row["id"],family=ex["family"],role=ex["role"],
                               question=ex["question"],candidate=row["candidate"],
                               feedback=row["feedback"],source="reviewed mock interview"))
    return Response(json.dumps(result,ensure_ascii=False,indent=2),media_type="application/json",
                    headers={"Content-Disposition":'attachment; filename="approved-khmer-feedback.json"'})


router.include_router(admin)

if __name__ == "__main__":
    print(issue_code())
