"""Select a verified Khmer worked example for the task the user is asking about."""

from dataclasses import replace
from functools import lru_cache
import re

from sampheas_ai.assistant import KNOWLEDGE, canonical, read_guide
from sampheas_ai.feedback import normalize


GUIDE = KNOWLEDGE.with_name("verified-interview-examples.md")
NUMERIC_DATE = re.compile(r"(?<![0-9])[0-9]{1,4}[/-][0-9]{1,2}[/-][0-9]{2,4}(?![0-9])")

# The first applicable task wins. More specific matches precede general data handling.
TASK_HINTS = (
    ("sql_zero_count", (("sql", "left join"), ("រាប់", "count"), ("គ្មាន", "រួមទាំង", "all", "zero"))),
    ("confidential_access", (("កំណត់ត្រាសម្ភាសន៍", "ពិន្ទុសម្ភាសន៍", "កំណត់ត្រាវាយតម្លៃ", "candidate records"),
                             ("ផ្ទាល់ខ្លួន", "បណ្តាញក្រៅ", "personal email", "personal account"))),
    ("candidate_evidence", (("បេក្ខជន", "សម្ភាសន៍", "candidate"), ("ពិន្ទុ", "វាយតម្លៃ", "ចំណាប់អារម្មណ៍", "rating"))),
    ("shift_handoff", (("វេនបន្ទាប់", "អ្នកទទួលបន្ត", "next shift", "handoff"), ("កត់", "ប្រគល់", "តាមដាន", "record"))),
    ("version_recovery", (("កំណែ", "version"), ("ស្តារ", "ដាក់ជំនួស", "លុបបាត់", "restore", "recover"))),
    ("report_correction", (("របាយការណ៍", "តារាងលទ្ធផល", "report"),
                           ("ផ្ញើ", "ចែករំលែក", "sent"), ("រកឃើញ", "បានលុបចោល", "ខុស", "wrong", "error"))),
    ("report_coverage", (("ខុសគ្នា", "មិនគ្រប់", "មិនពេញ", "ពាក់កណ្តាល", "coverage", "missing days"),
                         ("សាខា", "របាយការណ៍", "ប្រៀបធៀប", "report", "compare"))),
    ("observation_window", (("រយៈពេល", "ថ្ងៃបន្ទាប់", "ថ្ងៃពេញ", "window"),
                            ("កន្លងផុត", "មិនទាន់គ្រប់", "eligible", "follow-up"),
                            ("អត្រា", "ភាគរយ", "rate"))),
    ("combined_rate", (("អត្រារួម", "អត្រាដោះស្រាយរួម", "combined rate", "pool"), ("ក្នុងចំណោម", "ភាគរយ", "out of", "average"))),
    ("source_identifiers", (("សូន្យខាងមុខ", "ដកសូន្យ", "leading zero"),
                             ("លេខកូដ", "លេខសម្គាល់", "លេខអ្នកផ្គត់ផ្គង់", "identifier", "code"))),
    ("missing_values", (("ទទេ", "បាត់", "missing", "blank"), ("សូន្យ", "0", "zero"), ("មធ្យម", "average", "mean"))),
    ("schedule_capacity", (("សម្ភាសន៍", "ណាត់ជួប", "interview", "appointment"),
                           ("ចន្លោះ", "គម្លាត", "gap"), ("នាទី", "minute"))),
    ("unit_conversion", (("ឯកតា", "គីឡូក្រាម", "សង់ទីម៉ែត្រ", "មីលីលីត្រ", "unit", "convert"),
                         ("បម្លែង", "ដូចគ្នា", "ស្តង់ដារ", "convert", "standard"))),
)
TASK_HINTS = tuple(
    (name, tuple(tuple(map(canonical, group)) for group in groups)) for name, groups in TASK_HINTS
)


@lru_cache(maxsize=1)
def worked_examples():
    examples = tuple(read_guide(GUIDE))
    by_task = {example.topic: example for example in examples}
    if len(by_task) != len(examples):
        raise ValueError("Each verified task must have a unique worked example.")
    return by_task


def match_task(question, role_id):
    compact = canonical(question)
    if NUMERIC_DATE.search(normalize(question)) and "sql" not in compact:
        if any(term in compact for term in ("utc", "ម៉ោងភ្នំពេញ", "timezone")):
            return "date_timezone"
        if any(term in compact for term in ("មួយណាត្រឹមត្រូវ", "ជួរដែលខុស", "តើជួរណាត្រឹមត្រូវ", "leapyear", "validdate")):
            return "date_validate"
        if any(term in compact for term in ("មិនទាន់", "មិនច្បាស់", "ទម្រង់ពីរ", "ambiguous", "unverified")):
            return "date_ambiguous"
        return "date_normalize"
    for name, groups in TASK_HINTS:
        if all(any(term in compact for term in group) for group in groups):
            return name
    if role_id == "customer_service" and "អតិថិជន" in compact and any(
        term in compact for term in ("តាមដាន", "ជូនដំណឹង", "ប្រាក់ត្រឡប់", "រកមិនឃើញ")
    ):
        return "customer_discrepancy"
    return None


def with_verified_example(plan, question, role_id=None):
    if not plan.messages:
        return plan
    task = match_task(question, role_id)
    if task is None:
        return plan
    example = worked_examples()[task]
    user = plan.messages[1]
    role, marker, actual = user["content"].partition("User's question\n")
    if not marker:
        return plan
    method = (
        "Verified worked example for the method only. Keep the user's facts, names, and numbers. "
        "Apply only the checks that address the user's question.\n"
        f"Example question\n{example.question}\n"
        f"Example answer\n{example.answer}\n"
        f"Coaching points\n{example.criteria}\n\n"
    )
    return replace(plan, messages=[plan.messages[0], {**user, "content": role + method + marker + actual}],
                   context=(*plan.context, example))
