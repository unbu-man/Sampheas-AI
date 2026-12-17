"""Serve the practice demo with the same question bank and rubrics as the notebook."""

import logging
import os
from time import perf_counter, time
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StringConstraints
from starlette.concurrency import run_in_threadpool
from starlette.staticfiles import StaticFiles

from sampheas_ai import learning, voice, voice_interview
from sampheas_ai.remote_feedback import colab_grader
from sampheas_ai.catalog_db import configured_catalog
from sampheas_ai.feedback_review import review_feedback
from sampheas_ai.assistant import load_assistant
from sampheas_ai.career import matching_careers
from sampheas_ai.chat_model import available_generator
from sampheas_ai.feedback import load_feedback_engine, load_v3_practice_engine
from sampheas_ai.rubric_feedback import configured_rubric_feedback


BUILD_DIR = Path(__file__).resolve().parents[1] / "web" / "dist"
MAX_ANSWER_LENGTH = 2500
ROLE_LABELS = {
    "junior_data_analyst": "Junior Data Analyst",
    "customer_service": "Customer Service",
    "accountant": "Accountant",
    "hr_reporting_assistant": "HR Reporting Assistant",
    "hr_assistant": "HR Assistant",
    "it_support_staff": "IT Support Staff",
}
CATEGORIES = {
    "general": "General",
    "behavioral": "Behavioral",
    "technical": "Technical",
}
GENERAL_DELIVERY_TIP = (
    "ពេលហាត់និយាយ សាកចាប់ផ្ដើមដោយឆ្លើយត្រង់ទៅសំណួរ។ "
    "បន្ទាប់មកជ្រើសតែព័ត៌មានដែលគាំទ្រចម្លើយ ហើយនិយាយឱ្យខ្លីច្បាស់។"
)
engine = load_feedback_engine()
app = FastAPI(title="Sampheas-AI")
app.include_router(learning.router)


class InterviewCORS(CORSMiddleware):
    """Only the local interview UI can call the companion T4 service."""
    async def __call__(self, scope, receive, send):
        if scope.get("path") in {"/api/runtime", "/api/practice/turn"}:
            return await super().__call__(scope, receive, send)
        return await self.app(scope, receive, send)


if os.getenv("SAMPHEAS_COLAB_QUEUE"):
    app.add_middleware(InterviewCORS,
                       allow_origins=["http://127.0.0.1:8765", "http://localhost:8765"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


AnswerText = Annotated[str, StringConstraints(max_length=MAX_ANSWER_LENGTH)]


class CandidateAnswer(BaseModel):
    question_id: Annotated[str, StringConstraints(min_length=1, max_length=32)]
    answer: AnswerText


class PracticeTurn(CandidateAnswer):
    role_id: str | None = None
    first_answer: AnswerText | None = None
    allow_follow_up: bool = True
    feedback_mode: Literal["auto", "rules", "colab", "gpu", "cpu"] = "auto"


class VoiceAnswer(BaseModel):
    answer: AnswerText
    first_answer: AnswerText | None = None
    question_id: str = voice.QUESTION_ID


class InterviewQuestion(BaseModel):
    question: Annotated[str, StringConstraints(min_length=1, max_length=1200)]
    role_id: Annotated[str, StringConstraints(max_length=64)] | None = None


class CareerReply(BaseModel):
    seen_ids: Annotated[list[Annotated[str, StringConstraints(max_length=48)]], Field(max_length=600)] = Field(default_factory=list)
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]


def get_question(question_id):
    row = engine.questions.get(question_id)
    if row is None:
        raise HTTPException(status_code=404, detail="This interview question could not be found.")
    return row


@app.get("/api/catalog")
def catalog():
    return build_catalog(engine.questions.values())


@app.get("/api/practice/catalog")
def practice_catalog():
    db = configured_catalog()
    return build_catalog(db.questions() if db else load_v3_practice_engine().questions.values())


@app.get("/api/runtime")
def runtime():
    db = configured_catalog()
    info = db.counts() if db else {"storage": "files"}
    remote = colab_grader()
    grader = remote or configured_rubric_feedback()
    if remote:
        try:
            info["colab_online"] = time() - (remote.queue / "online").stat().st_mtime < 120
        except FileNotFoundError:
            info["colab_online"] = False
    if grader and os.getenv("SAMPHEAS_CPU_GEMMA") == "1":
        info["cpu_forward_passes"] = grader.backend.calls
    return {**info, "interview": "gemma_and_rules" if grader else "rules",
            "checkpoint": getattr(grader, "checkpoint", None),
            "remote_interview": bool(remote)}


@app.middleware("http")
async def action_log(request: Request, call_next):
    started = perf_counter()
    response = await call_next(request)
    if request.url.path.startswith(("/api/learning", "/api/practice/turn")):
        response.headers["Cache-Control"] = "no-store"
    route = request.scope.get("route")
    if request.method == "POST" and route:
        logging.getLogger("uvicorn.error").info(
            "action=%s status=%d duration_ms=%.1f", route.name, response.status_code,
            (perf_counter() - started) * 1000)
    return response


def role_label(role_id):
    return ROLE_LABELS.get(role_id, role_id.replace("_", " ").title())


def build_catalog(questions):
    roles = {row["role_id"]: row["role"] for row in questions if row["role_id"] != "all_positions"}
    return {
        "roles": [{"id": key, "label": role_label(key), "khmer": label}
                  for key, label in roles.items()],
        "categories": [{"id": key, "label": label} for key, label in CATEGORIES.items()],
        "questions": [public_question(row) for row in questions],
        "max_answer_length": MAX_ANSWER_LENGTH,
    }


def public_question(row):
    return {field: row[field] for field in ("question_id", "role_id", "category", "topic", "question")}


@app.get("/api/questions/{question_id}/sample")
def sample(question_id: str):
    row = get_question(question_id)
    return {"question_id": question_id, "sample_answer": row["answer"], "answer_criteria": row["answer_criteria"]}


@app.get("/api/assistant/roles")
def assistant_roles():
    if db := configured_catalog():
        return db.roles()
    assistant = load_assistant()
    starters = {role_id: {} for role_id in assistant.roles}
    for reference in assistant.references:
        if reference.candidate_answer or reference.role_id not in starters:
            continue
        by_category = starters[reference.role_id]
        if reference.id == "DA-007":
            by_category["technical"] = reference
        else:
            by_category.setdefault(reference.category, reference)

    return [{
        "id": identifier,
        "label": role_label(identifier),
        "khmer": label,
        "starters": [
            {"category": category, "question": starters[identifier][category].question}
            for category in CATEGORIES if category in starters[identifier]
        ],
    } for identifier, label in assistant.roles.items()]


@app.post("/api/assistant/career")
def assistant_career(reply: CareerReply):
    matches = matching_careers(reply.text, assistant_roles())
    if len(matches) == 1:
        role = matches[0]
        return {"role": role, "message": f"បានហើយ។ យើងនឹងហាត់សម្រាប់មុខតំណែង {role['khmer']}។"}
    if matches:
        titles = " ឬ ".join(role["khmer"] for role in matches)
        return {"role": None, "message": f"តើអ្នកចង់ហាត់សម្រាប់មុខតំណែង {titles} មួយណាមុន?"}
    return {
        "role": None,
        "message": "តើអ្នកអាចប្រាប់ឈ្មោះមុខតំណែងឱ្យច្បាស់ជាងនេះបានទេ? ឧទាហរណ៍ អ្នកវិភាគទិន្នន័យ ឬគណនេយ្យករ។",
    }


@app.post("/api/practice/start")
def practice_start(candidate: CareerReply):
    match = assistant_career(candidate)
    role = match["role"]
    questions, reset = [], False
    if role:
        db = configured_catalog()
        bank = db.questions(role["id"]) if db else load_v3_practice_engine().questions.values()
        selected, reset = voice_interview.plan(bank, role["id"], candidate.seen_ids)
        questions = [public_question(row) for row in selected]
    return {"message": match["message"], "questions": questions, "max_answer_length": MAX_ANSWER_LENGTH,
            "reset_history": reset, "role_id": role["id"] if role else None}


@app.post("/api/assistant/answer")
def assistant_answer(prompt: InterviewQuestion):
    db = configured_catalog()
    if db and (ref := db.exact(prompt.question, prompt.role_id)):
        return {"status": "answered", "answer": ref.answer, "sources": [ref.source()]}
    assistant = db.assistant() if db else load_assistant()
    if prompt.role_id and prompt.role_id not in assistant.roles:
        raise HTTPException(status_code=422, detail="Choose a supported interview career.")
    return assistant.answer(prompt.question, prompt.role_id, available_generator)


@app.post("/api/feedback")
def feedback(candidate: CandidateAnswer):
    get_question(candidate.question_id)
    result = engine.assess(candidate.question_id, candidate.answer)
    return {key: result[key] for key in (
        "question_id", "status", "feedback", "evidence", "matched_checks", "unconfirmed_checks",
    )}


@app.post("/api/practice/turn")
def practice_turn(candidate: PracticeTurn):
    practice_engine = engine
    if candidate.question_id.startswith("V3-"):
        db = configured_catalog()
        practice_engine = db.engine(candidate.question_id) if db else load_v3_practice_engine()
    question = practice_engine.questions.get(candidate.question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="This interview question could not be found.")
    answer = candidate.answer.strip()
    first_answer = (candidate.first_answer or "").strip()
    if first_answer and any(char.isalnum() for char in answer):
        answer = f"{first_answer}\n{answer}"
    discussion = candidate.allow_follow_up and not first_answer
    guided = candidate.question_id.startswith("V3-") and not candidate.allow_follow_up
    technical = guided and question["category"] == "technical"
    grader = None
    transport = "local"
    if candidate.question_id.startswith("V3-") and not discussion:
        if candidate.feedback_mode in {"auto", "colab"}:
            grader = colab_grader()
            if grader:
                transport = "colab"
            elif candidate.feedback_mode == "colab":
                raise HTTPException(503, "Colab is offline. Start the launcher or choose Local rules.")
        if not grader and candidate.feedback_mode in {"auto", "gpu", "cpu"}:
            grader = configured_rubric_feedback()
            if grader:
                transport = "cpu" if os.getenv("SAMPHEAS_CPU_GEMMA") == "1" else "gpu"
            if candidate.feedback_mode != "auto" and transport != candidate.feedback_mode:
                raise HTTPException(503, "The local model is unavailable. Choose Local rules.")
    result = (grader.assess(practice_engine, candidate.question_id, answer) if grader else
              practice_engine.assess(candidate.question_id, answer, discussion=discussion))
    if guided:
        result = review_feedback(result, answer, practice_engine.rules[candidate.question_id])
        logging.getLogger("uvicorn.error").info(
            "action=feedback source=%s outcome=%s transport=%s",
            result.get("feedback_source","rules"), result["status"], transport)
    follow_up = (
        discussion
        and result["status"] in {"coaching", "needs_detail"}
        and bool(result["unconfirmed_checks"])
    )
    reply = {"status": result["status"], "feedback": result["feedback"], "follow_up": follow_up}
    if guided:
        reply["feedback_transport"] = transport
        reply["feedback_source"] = result.get("feedback_source", "rules")
        info = getattr(grader, "checkpoint", None)
        if reply["feedback_source"] == "gemma" and isinstance(info, dict):
            reply["adapter_sha256"] = info["adapter_sha256"]
            reply["device"] = info["device"]
    if result.get("scope_outcome"):
        reply["scope_outcome"] = result["scope_outcome"]
    if not follow_up and result["status"] != "answer_needed":
        reply["sample_answer"] = question["answer"]
        if guided and result["status"] == "needs_detail" and result.get("feedback_source", "rules") == "rules":
            reply["feedback"] = (
                "ខ្ញុំមិនទាន់អាចផ្ទៀងផ្ទាត់ចំណុចសំខាន់ៗក្នុងចម្លើយនេះបានច្បាស់ទេ។ "
                "សាកប្រៀបធៀបចម្លើយរបស់អ្នកជាមួយចម្លើយគំរូខាងក្រោម។"
            )
        if technical:
            reply["technical_outcome"] = technical_outcome(result)
        if (guided and question["category"] == "general" and result["status"] == "coaching"
                and not result["unconfirmed_checks"]):
            reply["feedback"] += " " + GENERAL_DELIVERY_TIP
        if guided and learning.configured():
            role = {"id": question["role_id"], "khmer": question["role"]}
            if role["id"] == "all_positions" and candidate.role_id:
                role = next((r for r in assistant_roles() if r["id"] == candidate.role_id),role)
            reply["review_receipt"] = learning.offer(question,answer,reply,role,info)
    return reply


def technical_outcome(result):
    if result["status"] == "needs_correction":
        return "correction"
    if not result["unconfirmed_checks"]:
        return "matched"
    return "partial" if result["matched_checks"] else "unverified"


VOICE_CAREER = {"id": "career", "text": "តើអ្នកចង់ហាត់សម្ភាសន៍សម្រាប់មុខតំណែងអ្វី?"}


@app.get("/api/voice/session")
def voice_session():
    return {
        "career_prompt": VOICE_CAREER,
        "role_labels": {r["id"]: r["label"] for r in assistant_roles()},
        "prompt": voice.prompt(),
        "scenarios": [{**voice.prompt(question_id), "label": label}
                      for question_id, (label, _) in voice.SCENARIOS.items()],
        "speech_ready": voice.speech_available(),
        "max_seconds": voice.MAX_SECONDS,
        "max_answer_length": MAX_ANSWER_LENGTH,
    }


@app.get("/api/voice/prompts/{prompt_id}/audio")
def voice_audio(prompt_id: str):
    if prompt_id == VOICE_CAREER["id"]:
        return spoken_audio(VOICE_CAREER["text"])
    if prompt_id.startswith("V3-"):
        question = load_v3_practice_engine().questions.get(prompt_id)
        if question:
            return spoken_audio(question["question"])
    if prompt_id in voice.SCENARIOS:
        return spoken_audio(*voice.SCENARIOS[prompt_id][1])
    if prompt_id not in voice.FOLLOW_UPS:
        raise HTTPException(status_code=404, detail="This voice question could not be found.")
    return spoken_audio(voice.prompt(prompt_id)["text"])


def spoken_audio(text, *following_sentences):
    try:
        audio = voice.synthesize(text, *following_sentences)
    except voice.SpeechUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return Response(audio, media_type="audio/wav")


@app.post("/api/voice/transcribe")
async def voice_transcribe(request: Request, prompt_id: str = ""):
    media_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    if media_type not in voice.AUDIO_FORMATS:
        raise HTTPException(status_code=415, detail="This browser recording format is unsupported.")
    audio = bytearray()
    async for chunk in request.stream():
        if len(audio) + len(chunk) > voice.MAX_AUDIO_BYTES:
            raise HTTPException(status_code=413, detail="The recording is too large. Try a shorter answer.")
        audio.extend(chunk)
    context = None
    if prompt_id == VOICE_CAREER["id"]:
        context = "career"
    elif prompt_id.startswith("V3-"):
        question = load_v3_practice_engine().questions.get(prompt_id)
        if question and question["category"] == "behavioral":
            context = "behavioral"
    originals = []
    try:
        text = await run_in_threadpool(voice.transcribe, bytes(audio), media_type,
                                       context=context, originals=originals)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except voice.SpeechUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    original = "។ ".join(originals).strip()
    if context and original and original != text:
        return {"transcript": text, "raw_transcript": original}
    return {"transcript": text}


@app.post("/api/voice/answer")
def voice_answer(candidate: VoiceAnswer):
    question_id = candidate.question_id
    if question_id.startswith("V3-"):
        db = configured_catalog()
        bank = db.engine(question_id) if db else load_v3_practice_engine()
        if question_id not in bank.questions:
            raise HTTPException(status_code=422, detail="Choose a valid practice question.")
        try:
            return voice_interview.answer_turn(bank, question_id, candidate.answer, candidate.first_answer)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
    if question_id not in voice.SCENARIOS:
        raise HTTPException(status_code=404, detail="This voice question could not be found.")
    if candidate.first_answer is None:
        result = voice.assess_first_answer(engine, candidate.answer, question_id)
        follow_up = None if result["status"] == "answer_needed" else voice.next_prompt(result)
    else:
        first = voice.assess_first_answer(engine, candidate.first_answer, question_id)
        if first["status"] == "answer_needed":
            raise HTTPException(status_code=422, detail="Confirm your answer to the first question first.")
        selected = voice.next_prompt(first)
        if selected is None:
            raise HTTPException(status_code=422, detail="This interview has no pending follow-up.")
        result = voice.assess_follow_up(engine, selected["id"], candidate.answer, question_id)
        follow_up = None
    return {
        "status": result["status"], "feedback": result["feedback"], "follow_up": follow_up,
        "spoken_reply": voice.spoken_reply(result, follow_up),
    }


@app.post("/api/voice/reply-audio")
def voice_reply_audio(candidate: VoiceAnswer):
    reply = voice_answer(candidate)["spoken_reply"]
    if not reply:
        raise HTTPException(status_code=422, detail="Send an answer before playing a reply.")
    return spoken_audio(reply)


if (BUILD_DIR / "index.html").is_file():
    app.mount("/", StaticFiles(directory=BUILD_DIR, html=True), name="demo")
else:
    @app.get("/", include_in_schema=False)
    def missing_build():
        raise HTTPException(status_code=503, detail="Build the React app with npm --prefix web run build.")
