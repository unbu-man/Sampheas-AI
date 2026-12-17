"""Full-interview scheduling and one evidence-based follow-up per question."""
import random
import re

from .feedback import excerpt
from .feedback_review import review_feedback
from .voice import spoken_coaching


def plan(bank, role_id, history):
    """Deal only unseen prompts. A finished cycle starts a new shuffled bank."""
    rows = [r for r in bank if r["role_id"] == role_id]
    ids = {r["question_id"] for r in rows}
    seen = list(dict.fromkeys(q for q in history if q in ids))
    reset = bool(rows) and len(seen) == len(ids)
    avoid = set(seen[-4:] if reset else seen)
    remaining = [r for r in rows if r["question_id"] not in avoid]
    questions = []
    for kind, count in (("general", 1), ("behavioral", 1), ("technical", 2)):
        candidates = [r for r in remaining if r["category"] == kind]
        # Spread fourteen technical questions over eight complete interviews.
        if kind == "technical" and not reset:
            rounds = max(sum(r["category"] == t for r in remaining) for t in ("general","behavioral"))
            if len(candidates) <= rounds:
                count = 1
        questions.extend(random.sample(candidates, min(count, len(candidates))))
    return questions, reset


def _review(bank, qid, text):
    result = bank.assess(qid, text, discussion=False)
    return review_feedback(result, text, bank.rules[qid])


def _probe(bank, result):
    """Prefer the reviewed substep, especially for a partially met compound check."""
    if result["status"] not in ("coaching", "needs_detail") or result.get("scope_outcome") in ("out_of_scope","over_scope"):
        return None
    missing = result["unconfirmed_checks"]
    if not missing:
        return None
    qid = result["question_id"]
    rubric = bank.rules[qid]
    check = next((c for c in rubric["checks"] if c["id"] == missing[0]), None)
    # Never turn quoted user text into a question spoken by the interviewer.
    clean = re.sub("«.*?»", "", result["feedback"], flags=re.S)
    questions = re.findall(r"[^។?!]+\?", clean)
    if questions:
        return questions[0].strip()
    if check:
        prompt = check.get("discussion") or check["advice"]
        if "?" in prompt:
            return prompt.split("?")[0].strip()+"?"
        return f"តើអ្នកអាចបញ្ជាក់បន្ថែមអំពី{check['note']}បានទេ?"
    # Some guided technical reviews split checks into finer keys.
    return None


def _credit(result, latest):
    details = [e for e in result["evidence"] if e["kind"] == "recognized_detail"]
    if not details:
        return f"ខ្ញុំឮថា «{excerpt(latest, 105)}»។ ខ្ញុំមិនទាន់យល់ច្បាស់ពីវិធីរបស់អ្នកទេ។"
    item = next((e for e in details if e["quote"] in latest), details[0])
    return f"អ្នកបានលើកឡើងថា «{excerpt(item['quote'], 105)}»។"


def answer_turn(bank, qid, answer, first=None):
    """Reassess both answers together. Follow-ups never open a second loop."""
    latest = text = answer.strip()
    new_card = bank.questions[qid].get("source") == "khmer_voice_practice"
    if first is not None:
        previous = _review(bank, qid, first.strip())
        if not _probe(bank, previous):
            raise ValueError("This question has no pending follow-up.")
    if first is not None and any(c.isalnum() for c in text):
        text = first.strip() + "\n" + text
    result = _review(bank, qid, text)
    status = result["status"]
    follow = None
    feedback = spoken_coaching(qid, text, result)
    spoken = feedback[:320]
    prompt = _probe(bank, result)
    if status == "answer_needed":
        spoken = ""
    elif prompt and first is None:
        feedback = _credit(result, latest)
        follow = {"id": qid, "text": prompt}
        spoken = "អរគុណ។ " + prompt
    elif prompt and first is not None:
        # End with coaching, not another unanswered interview question.
        if new_card:
            key = result["unconfirmed_checks"][0]
            example = next(c["example"] for c in bank.rules[qid]["checks"] if c["id"] == key)
            tip = f"អ្នកអាចបន្ថែមឧទាហរណ៍ដូចជា «{example}»។"
            feedback = _credit(result, latest) + " " + tip
        elif prompt == _probe(bank, previous):
            feedback = "សូមបន្ថែមព័ត៌មានជាក់លាក់អំពីចំណុចដែលខ្ញុំបានសួរបន្ថែម។"
            if result["matched_checks"]:
                feedback = _credit(result, latest) + " " + feedback
        else:
            feedback = "សម្រាប់លើកក្រោយ សូមត្រៀមឧទាហរណ៍ឆ្លើយសំណួរនេះផង។ " + prompt
        spoken = tip if new_card else feedback[:320]
    elif status == "coaching" and not result["unconfirmed_checks"] and new_card:
        feedback = _credit(result, latest) + " អ្នកបានពន្យល់ចំណុចសំខាន់ទាំងពីរច្បាស់ហើយ។"
        spoken = "អរគុណ។ អ្នកបានពន្យល់ចំណុចសំខាន់ទាំងពីរច្បាស់ហើយ។"
    return dict(status=status,feedback=feedback,feedback_source="rules",follow_up=follow,
                spoken_reply=spoken,matched_checks=result["matched_checks"],unconfirmed_checks=result["unconfirmed_checks"])
