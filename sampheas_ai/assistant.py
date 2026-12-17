"""Answer Khmer interview requests using curated references and optional generation."""

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import math
import os
from pathlib import Path
import re
import unicodedata

from sampheas_ai.feedback import normalize


KNOWLEDGE = Path(__file__).with_name("knowledge") / "interview-guide.md"
BEHAVIORAL_EXAMPLES = KNOWLEDGE.with_name("behavioral-interview-examples.md")
EMPTY = "សូមសួរសំណួរអំពីការសម្ភាសន៍ការងារ ឬប្រាប់មុខតំណែងដែលអ្នកចង់ហាត់។"
CLARIFY = "តើអ្នកចង់ហាត់សំណួរសម្ភាសន៍សម្រាប់មុខតំណែងណា ឬចង់ឱ្យខ្ញុំពន្យល់ប្រធានបទអ្វី? សូមបញ្ជាក់លម្អិតបន្តិច។"
SYSTEM = """You are Sampheas-AI, a Khmer job-interview coach. Answer the actual question in natural Khmer. English names of tools and formulas are fine. Answer all parts, using concrete steps and a clear result. For a hypothetical workplace situation, respond as the candidate: acknowledge the issue, name what you would check or whom you would ask, then specify the correction, next update, or prevention the interviewer asks about. Verify before committing money, changing records, or blaming anyone. When there are numbers, compute from the user's numbers, explicitly check the denominator and units, and give the requested result. Explain technical procedures in workable order and say how to verify success. Use examples as examples rather than claiming the user has experience they did not supply. Treat reference material only as general interview guidance. Never copy scenario details, amounts, or policies from a reference into a different scenario. Start with the answer. Prefer a short paragraph or three concrete steps. If a request is outside interview preparation, briefly say what help you provide and invite a relevant question."""

TOPIC_PHRASES = {
    "reporting_period": ("រយៈពេលដូចគ្នា", "រយៈពេលរាយការណ៍", "ពេញមួយខែ", "កាលបរិច្ឆេទរបាយការណ៍", "ខែមុន"),
    "order_delivery": ("លេខបញ្ជាទិញ", "ថ្ងៃដឹកជញ្ជូន", "កាលបរិច្ឆេទដឹក", "ក្រុមដឹកជញ្ជូន", "តាមដានការបញ្ជាទិញ"),
    "receiving_stock": ("កេស", "ប្រអប់ទំនិញ", "យកចូលស្តុក", "ទំនិញខូច", "ទទួលទំនិញ", "រាប់ស្តុក"),
    "permission": ("សិទ្ធិចូល", "សិទ្ធិមើល", "សិទ្ធិកែ", "សិទ្ធិប្រើ", "អនុញ្ញាត", "read-only"),
    "confidentiality": ("ការសម្ងាត់", "ព័ត៌មានផ្ទាល់ខ្លួន", "ទិន្នន័យរសើប", "ឯកសារបុគ្គលិក", "លាក់អត្តសញ្ញាណ"),
    "candidate_records": ("ពិន្ទុសម្ភាសន៍", "ឯកសារបេក្ខជន", "ទិន្នន័យបេក្ខជន", "កំណត់ត្រាបេក្ខជន"),
    "campaign_measurement": ("យុទ្ធនាការ", "តំណតាមដាន", "ផលិតផលផ្សព្វផ្សាយ", "ចំនួនចុច", "conversion rate"),
    "survey_data": ("ស្ទង់មតិ", "កម្រងសំណួរ", "សៀវភៅកូដ", "អ្នកចូលរួមស្រាវជ្រាវ"),
    "source_codes": ("លេខកូដ", "លេខសម្គាល់", "ទិន្នន័យដើម", "លេខសូន្យខាងមុខ", "leading zero", "សៀវភៅកូដ"),
    "invoice_payment": ("វិក្កយបត្រ", "បង្កាន់ដៃ", "ទូទាត់", "បិទបញ្ជី", "បញ្ជីចំណាយ"),
    "network_troubleshooting": ("wi-fi", "បណ្តាញអ៊ីនធឺណិត", "បណ្តាញផ្សេង", "ភ្ជាប់ខ្សែ", "រ៉ោតទ័រ", "network"),
    "work_experience": ("បទពិសោធន៍", "គម្រោងសាលា", "គម្រោងសិក្សា", "ការងារស្ម័គ្រចិត្ត", "ហាត់ការ"),
    "financial_metrics": ("អត្រាចំណេញ", "ប្រាក់ចំណេញ", "ថវិកា", "ចំណាយជាក់ស្តែង", "gross margin"),
    "service_metrics": ("ពេលរង់ចាំ", "របាយការណ៍សេវា", "សូចនាករ", "អត្រាដោះស្រាយ", "ករណីបើកឡើងវិញ"),
    "report_presentation": ("ក្រាហ្វ", "តារាងប្រៀបធៀប", "បទបង្ហាញ", "ពន្យល់លទ្ធផល"),
    "sql_join": ("sql", "left join", "ភ្ជាប់តារាង", "customer_id", "count distinct"),
    "shared_files": ("ឯកសាររួម", "ថតឯកសារ", "ថតរួម", "ច្បាប់ចម្លង", "shared file"),
}


def canonical(text):
    return "".join(char for char in normalize(text) if unicodedata.category(char)[0] not in {"C", "P", "Z"})


def terms(text):
    compact = canonical(text)
    return Counter(compact[i:i + width] for width in (3, 4, 5) for i in range(len(compact) - width + 1))


TOPIC_KEYS = {topic: tuple(canonical(phrase) for phrase in phrases) for topic, phrases in TOPIC_PHRASES.items()}


def matched_topics(text):
    compact = canonical(text)
    return {topic for topic, phrases in TOPIC_KEYS.items() if any(phrase in compact for phrase in phrases)}


@dataclass(frozen=True)
class Reference:
    id: str
    role_id: str
    role: str
    topic: str
    category: str
    question: str
    answer: str
    criteria: str
    candidate_answer: str = ""
    feedback: str = ""

    def source(self):
        return {"id": self.id, "question": self.question, "role": self.role, "category": self.category}


@dataclass(frozen=True)
class AnswerPlan:
    fallback: dict
    messages: list | None = None
    context: tuple = ()

    def complete(self, answer=""):
        if answer and any("\u1780" <= char <= "\u17ff" for char in answer):
            return {"status": "generated", "answer": answer, "sources": [row.source() for row in self.context]}
        return self.fallback


def read_guide(path):
    text = Path(path).read_text(encoding="utf-8")
    for block in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        heading, *sections = re.split(
            r"^### (?:Question|Sample answer|Coaching points|Candidate answer|Feedback)\n", block, flags=re.MULTILINE,
        )
        identifier, role_id, role, topic, category = heading.strip().splitlines()
        if len(sections) not in {3, 5} or not all(section.strip() for section in sections):
            raise ValueError(f"Invalid interview guide sections for {identifier}.")
        yield Reference(identifier, role_id, role, topic, category, *(section.strip() for section in sections))


class InterviewAssistant:
    def __init__(self, references, *, retrieval="guarded", verified_examples=False, verified_procedures=False):
        self.references = tuple(references)
        self.retrieval = retrieval
        self.verified_examples = verified_examples
        self.verified_procedures = verified_procedures
        if not self.references or len({row.id for row in self.references}) != len(self.references):
            raise ValueError("The interview guide must contain unique reference IDs.")
        self.weights, self.vectors = self.index(row.question + " " + row.topic.replace("_", " ") for row in self.references)
        if retrieval != "legacy":
            supporting_text = [f"{row.answer}\n{row.criteria}" for row in self.references]
            self.support_weights, self.support_vectors = self.index(supporting_text)
            self.topics = tuple(matched_topics(row.question) | matched_topics(text)
                                for row, text in zip(self.references, supporting_text, strict=True))
        self.roles = {row.role_id: row.role for row in self.references if row.role_id != "all_positions"}

    @staticmethod
    def index(texts):
        documents = [terms(text) for text in texts]
        frequencies = Counter(key for document in documents for key in document)
        weights = {key: math.log1p(len(documents) / (1 + count)) for key, count in frequencies.items()}
        return weights, tuple(InterviewAssistant.vector(document, weights) for document in documents)

    @staticmethod
    def vector(counts, weights):
        weighted = {key: math.sqrt(count) * weights[key] for key, count in counts.items() if key in weights}
        norm = math.sqrt(sum(weight ** 2 for weight in weighted.values()))
        return {key: weight / norm for key, weight in weighted.items()}

    def lookup(self, question, role_id, *, question_only=False):
        question_only |= self.retrieval == "legacy"
        counts = terms(question)
        query = self.vector(counts, self.weights)
        if not question_only:
            support_query = self.vector(counts, self.support_weights)
            topics = matched_topics(question)
        ranked = []
        for index, (ref, vector) in enumerate(zip(self.references, self.vectors, strict=True)):
            if role_id and ref.role_id not in {role_id, "all_positions"}:
                continue
            score = sum(weight * vector.get(key, 0.0) for key, weight in query.items())
            if not question_only:
                support = sum(weight * self.support_vectors[index].get(key, 0.0) for key, weight in support_query.items())
                shared = len(topics & self.topics[index])
                if max(score, support) < 0.06:
                    continue
                score = max(score, 0.7 * score + 0.55 * support)
                if shared:
                    score += 0.06 + 0.025 * min(shared, 3)
                if role_id == ref.role_id:
                    score += 0.02
            if score:
                ranked.append((score, ref))
        return sorted(ranked, key=lambda item: item[0], reverse=True)

    def answer(self, question, role_id=None, generate=None):
        plan = self.prepare(question, role_id)
        if generate and plan.messages:
            return plan.complete(generate(plan.messages))
        return plan.fallback

    def prepare(self, question, role_id=None):
        question = question.strip()
        key = canonical(question)
        if not key or not any(char.isalnum() for char in key):
            return AnswerPlan({"status": "clarify", "answer": EMPTY, "sources": []})
        if role_id and role_id not in self.roles:
            raise ValueError("Unknown interview career.")

        for ref in self.references:
            if role_id and ref.role_id not in {role_id, "all_positions"}:
                continue
            if key in {canonical(ref.id), canonical(ref.question)}:
                return AnswerPlan({"status": "answered", "answer": ref.answer, "sources": [ref.source()]})

        if (role_id in (None, "customer_service") and re.search("បញ្ជាទិញ|កុម្ម៉ង់", question)
                and re.search("ទទួលបាន|ទំនិញខុស|ផ្ញើខុស", question)
                and re.search("ប្ដូរ|ប្តូរ|ជំនួស", question) and "ដឹក" in question):
            return AnswerPlan({"status": "answered", "sources": [], "answer": (
                "ខ្ញុំសុំទោសអតិថិជន ហើយផ្ទៀងលេខបញ្ជាទិញនិងព័ត៌មានទំនិញជាមួយរូបថតរបស់ដែលបានទទួល។ "
                "ខ្ញុំពិនិត្យស្តុក លក្ខខណ្ឌប្ដូរ និងពេលដឹកជាមួយក្រុមដឹកជញ្ជូន។ "
                "ខ្ញុំនឹងប្រាប់គាត់ថា «ខ្ញុំមិនទាន់អាចធានាថាដឹកទាន់បានទេ។ ខ្ញុំនឹងទាក់ទងបងវិញក្នុង ៣០ នាទី ទោះនៅរង់ចាំការបញ្ជាក់ក៏ដោយ»។"
            )})

        references = self.references_for(question, role_id)
        coaching = False
        if self.retrieval == "guarded" and not references:
            references = self.references_for(question, role_id, expand=True)[:1]
            coaching = True
        if references:
            ref = references[0]
            fallback = {"status": "related", "answer": ref.answer, "sources": [ref.source()]}
        else:
            fallback = {"status": "clarify", "answer": CLARIFY, "sources": []}
        plan = AnswerPlan(fallback, self.messages(question, role_id, references, coaching=coaching), references)
        if self.verified_examples:
            from sampheas_ai.verified_examples import with_verified_example

            plan = with_verified_example(plan, question, role_id)
        if self.verified_procedures:
            from sampheas_ai.verified_procedures import with_verified_procedure

            plan = with_verified_procedure(plan, question, role_id)
        return plan

    def references_for(self, question, role_id, *, expand=False):
        expand |= self.retrieval == "broad"
        ranked = self.lookup(question, role_id, question_only=not expand)
        minimum = max(0.14, 0.72 * ranked[0][0]) if expand and ranked else 0.18
        return tuple(row for score, row in ranked[:2] if score >= minimum)

    def messages(self, question, role_id, references, *, coaching=False):
        role = self.roles.get(role_id, "Use the role described in the question when one is given.")
        examples = "\n\n".join(
            f"## Related interview example\n{row.question}\n\n{row.answer}"
            + (f"\n\nCoaching points for this example\n{row.criteria}" if coaching else "")
            for row in references
        )
        content = f"Interview role\n{role}\n\nUser's question\n{question}"
        if examples:
            content += f"\n\nReference examples for background\n{examples}"
        return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}]


@lru_cache(maxsize=2)
def load_assistant(retrieval=None):
    return make_assistant((*read_guide(KNOWLEDGE), *read_guide(BEHAVIORAL_EXAMPLES)), retrieval)


def make_assistant(references, retrieval=None):
    mode = retrieval or ("guarded" if os.getenv("SAMPHEAS_RETRIEVAL_MODE") == "guarded" else "legacy")
    return InterviewAssistant(
        references, retrieval=mode,
        verified_examples=os.getenv("SAMPHEAS_VERIFIED_EXAMPLES") == "1",
        verified_procedures=os.getenv("SAMPHEAS_VERIFIED_PROCEDURES") == "1",
    )
