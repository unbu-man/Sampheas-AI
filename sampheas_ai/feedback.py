"""Give Khmer coaching for a selected interview question and a candidate reply."""

import argparse
import csv
import json
import re
import unicodedata
from dataclasses import dataclass, asdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path


QUESTION_BANK = Path(__file__).resolve().parents[1] / "output/sampheas_dataset_v2/interview_questions.csv"
RUBRICS = Path(__file__).with_name("feedback_rules.json")
V3_QUESTION_BANK = QUESTION_BANK.parents[1] / "sampheas_dataset_v3/interview_questions.csv"
V3_RUBRICS = RUBRICS.with_name("feedback_rules_v3.json")
V3_EXPANSION = QUESTION_BANK.parents[1] / "sampheas_dataset_v3_expansion/practice"
V3_EXPANSION_RUBRICS = RUBRICS.with_name("feedback_rules_v3_expansion.json")
PRACTICE_HEADING = re.compile(r"^## (V3-[A-Z]+-1\d\d) · (General|Behavioral|Technical) · (.+)$", re.MULTILINE)
CLAUSE_BREAK = re.compile(r"[។!?\n;]|\.(?=\s|$)|(?<![0-9០-៩]),|,(?![0-9០-៩])")
NEGATED = re.compile(
    r"(?:មិន|ពុំ|អត់|គ្មាន|កុំ|ជៀសវាង)\s*"
    r"(?:(?:ទាន់|ដែល|សូវ|បាន|អាច|គួរ|ត្រូវ|គ្រោង|នឹង|ធ្លាប់|ប្រើ|យក|ដាក់|ឆែក)\s*){0,4}$"
)
DENIED_AFTER = re.compile(r"^\s*(?:មិន|ពុំ|អត់)\s*(?:បានទេ|អាចទេ|ត្រឹមត្រូវទេ)")
PRIVATE_DATA = re.compile(
    r"ឈ្មោះ|លេខទូរសព្ទ|លេខទូរស័ព្ទ|លេខទាក់ទង|អាសយដ្ឋាន|អ៊ីមែល|ពិន្ទុ|ទិន្នន័យផ្ទាល់ខ្លួន|ប្រាក់ខែ|"
    r"បញ្ជីបៀវត្ស|ព័ត៌មានសម្ងាត់|ឯកសារផ្ទាល់ខ្លួន|លេខអត្តសញ្ញាណ|(?:ឯកសារ|សន្លឹក|មតិ|កំណត់ត្រា)វាយតម្លៃ"
)
PUBLIC_RECIPIENT = re.compile(
    r"សាធារណៈ|អ្នកគ្រប់គ្នា(?:អាច|មើល)|ក្រុម(?:\s*(?:facebook|telegram)\s*)?ធំ|មនុស្សគ្រប់គ្នា|"
    r"មើលបានគ្រប់គ្នា|អ្នកណាក៏(?:អាច)?(?:ចូល|មើល|ឃើញ|បើក)|បង្ហោះ.{0,110}លើ\s*facebook|"
    r"(?:អតិថិជន|ភ្ញៀវ|អ្នកទិញ|សមាជិក).{0,16}(?:ទាំងអស់|គ្រប់រូប)|គ្មានកំណត់សិទ្ធិ|គ្មានសិទ្ធិមើល"
)
DISCLOSURE_ACTION = re.compile(
    r"បង្ហោះ|បង្ហាញ|ចែករំលែក|ចែក(?=\s*(?:ឈ្មោះ|លេខ|បញ្ជី|អ៊ីមែល|អាសយដ្ឋាន|ឯកសារ|រូប))|ផ្ញើ|"
    r"បើក(?:សិទ្ធិ|ឱ្យ|តំណ|លីង)|ដាក់(?:ឱ្យមើល|ឯកសារ|ឈ្មោះ|តំណ|លីង)|ផ្សព្វផ្សាយ|ភ្ជាប់|បញ្ជូន"
)
OTHER_CANDIDATE = re.compile(
    r"(?:វាយតម្លៃ|ពិន្ទុ|ព័ត៌មាន).{0,45}(?:បេក្ខជន|អ្នកដទៃ).{0,30}(?:ម្នាក់|ផ្សេង|ដទៃ)"
    r".{0,44}(?:ទៅ|ឱ្យ).{0,16}(?:បេក្ខជន|អ្នកដទៃ).{0,30}(?:ផ្សេង|ដទៃ|គ្រប់|ម្នាក់ៗ)"
)
SCOPE_CLAUSE = re.compile(r"ប៉ុន្តែ(?=\s*ខ្ញុំ)|តែ(?=\s*ខ្ញុំនឹង)|ហើយ(?=\s*ខ្ញុំនឹង)")
REDACTION = re.compile(r"មិន(?:បង្ហាញ|បញ្ចូល|ភ្ជាប់|បញ្ចេញ)|ដក(?:ចេញ|ឈ្មោះ)|លុបឈ្មោះ|គ្មានឈ្មោះ|អនាមិក|បិទបាំង")
PRIVATE_DELIVERY = re.compile(r"សារ(?:ឯកជន|ដាច់ដោយឡែក)|ម្នាក់មួយសារ|ព័ត៌មាន.{0,12}របស់ខ្លួន|អ្នកទទួលដែលមានសិទ្ធិ")
APPROVAL_FIRST = re.compile(r"(?:បើ|ក្រោយ|បន្ទាប់ពី).{0,22}(?:មាន|ទទួល|បាន)(?:ការអនុញ្ញាត|ការអនុម័ត)|សុំ(?:ការអនុញ្ញាត|អនុម័ត).{0,22}(?:មុន|សិន)")
RESTRICTED_RECORD = re.compile(r"ប្រាក់ខែ|បញ្ជីបៀវត្ស|(?:ឯកសារ|សន្លឹក|មតិ|កំណត់ត្រា)វាយតម្លៃ|លេខអត្តសញ្ញាណ")
EXTERNAL_GROUP = re.compile(r"(?:ទៅ|ឱ្យ|ដល់)(?:ក្រុមអតិថិជន|ក្រុមអ្នកទិញ|អ្នកដេញថ្លៃខាងក្រៅ|អ្នកផ្គត់ផ្គង់ខាងក្រៅ|មនុស្សខាងក្រៅ)")
PUBLIC_DATA_ADVICE = (
    "កុំបង្ហោះ ឬចែករំលែកព័ត៌មានដែលអាចសម្គាល់បុគ្គលទៅអ្នកដែលគ្មានសិទ្ធិ។ "
    "ផ្ញើតែព័ត៌មានចាំបាច់តាមបណ្តាញឯកជនទៅអ្នកទទួលដែលមានសិទ្ធិ "
    "ឬចែកលទ្ធផលសរុបដែលមិនអាចសម្គាល់បុគ្គលបាន។"
)


@dataclass(frozen=True)
class Match:
    key: str
    quote: str
    note: str


def normalize(text):
    text = unicodedata.normalize("NFC", text).casefold()
    text = text.translate(str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789"))
    for variant, standard in (("ឲ្យ", "ឱ្យ"), ("ស្ដ", "ស្ត"), ("ប្ដ", "ប្ត"), ("ផ្ដ", "ផ្ត")):
        text = text.replace(variant, standard)
    return " ".join(text.replace("\u200b", "").split())


def clauses(answer):
    """Use literal spans for quotations, with a normalized copy for matching."""
    parts = []
    start = 0
    open_parens = 0
    for match in re.finditer(r"[()]|" + CLAUSE_BREAK.pattern, answer):
        delimiter = match[0]
        if delimiter == "(":
            open_parens += 1
        elif delimiter == ")":
            open_parens = max(0, open_parens - 1)
        elif delimiter not in {",", ";"} or not open_parens:
            parts.append(answer[start:match.start()].strip())
            start = match.end()
            open_parens = 0
    parts.append(answer[start:].strip())
    return [(part, normalize(part)) for part in parts if part.strip()]


def affirmed(text, start, end):
    return not NEGATED.search(text[max(0, start-38):start]) and not DENIED_AFTER.match(text[end:])


def phrase_indices(phrase, text):
    # Restrict English keyword matches to whole words without requiring spaces in Khmer.
    term = re.escape(normalize(phrase))
    if phrase[0].isascii() and phrase[0].isalnum():
        term = r"(?<![a-z0-9_])" + term
    if phrase[-1].isascii() and phrase[-1].isalnum():
        term += r"(?![a-z0-9_])"
    for match in re.finditer(term, text):
        if affirmed(text, match.start(), match.end()):
            yield match.start(), match.end()


def public_disclosure(segments):
    """Find direct publication of identifying information in an affirmative clause."""
    for literal, _ in segments:
        for span in SCOPE_CLAUSE.split(literal):
            text = normalize(span)
            if not PRIVATE_DATA.search(text) or REDACTION.search(text) or APPROVAL_FIRST.search(text):
                continue
            cross_candidate = OTHER_CANDIDATE.search(text)
            recipient = PUBLIC_RECIPIENT.search(text) or (RESTRICTED_RECORD.search(text) and EXTERNAL_GROUP.search(text))
            if not cross_candidate and (not recipient or PRIVATE_DELIVERY.search(text)):
                continue
            for action in DISCLOSURE_ACTION.finditer(text):
                if affirmed(text, action.start(), action.end()):
                    return Match("public_identifying_data", span.strip(), PUBLIC_DATA_ADVICE)
    return None


def has_required_evidence(check, quote):
    """Verify explicit result values before a criterion can be credited."""
    if not (required := check.get("required_evidence")):
        return True
    text = normalize(quote)
    numbers = {Decimal(match[0].replace(",", "")) for match in
               re.finditer(r"[-−]?[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?", text.replace("−", "-"))
               if affirmed(text, match.start(), match.end())}
    return all(any(Decimal(value) in numbers if value.isascii() and value.isdecimal()
                   else next(phrase_indices(value, text), None) is not None for value in alternatives)
               for alternatives in required)


def find_match(rule, segments):
    exceptions = tuple(map(normalize, rule.get("unless", [])))
    for pattern in rule.get("patterns", []):
        for literal, text in segments:
            if any(exception in text for exception in exceptions):
                continue
            matches = re.finditer(pattern, text)
            if any(affirmed(text, match.start(), match.end()) for match in matches) and has_required_evidence(rule, literal):
                return Match(rule["id"], literal, rule["note"])
    for phrases in rule.get("cues", []):
        for literal, text in segments:
            position = 0
            for phrase in phrases:
                match = next((bounds for bounds in phrase_indices(phrase, text)
                              if bounds[0] >= position), None)
                if match is None:
                    break
                if rule.get("ordered"):
                    position = match[1]
            else:
                if any(exception in text for exception in exceptions):
                    continue
                if not has_required_evidence(rule, literal):
                    continue
                return Match(rule["id"], literal, rule["note"])
    if number := rule.get("wrong_number"):
        expected = Decimal(number["expected"])
        for literal, text in segments:
            for match in re.finditer(number["pattern"], text):
                value = Decimal(match["value"].replace(",", ""))
                if value != expected and affirmed(text, match.start(), match.end()):
                    return Match(rule["id"], literal, rule["note"])
    return None


def excerpt(text, max_chars=170):
    if len(text) <= max_chars:
        return text
    # Prefer a space boundary. If a continuous Khmer span is longer, move past combining marks.
    split = text.rfind(" ", max_chars // 2, max_chars)
    if split == -1:
        split = max_chars
        while split < len(text) and unicodedata.category(text[split]).startswith("M"):
            split += 1
    return text[:split]


def load_feedback_engine(question_bank=QUESTION_BANK, rubrics=RUBRICS, *, split=None):
    """Read the new CSV and the matching coaching rules."""
    with Path(question_bank).open(encoding="utf-8-sig", newline="") as stream:
        questions = [row for row in csv.DictReader(stream, strict=True)
                     if split is None or row["split"] == split]
    return build_feedback_engine(questions, json.loads(Path(rubrics).read_text(encoding="utf-8")))


def build_feedback_engine(questions, rules):
    by_id = {row["question_id"]: row for row in questions}
    if len(by_id) != len(questions):
        raise ValueError("The question bank contains duplicate question IDs.")
    if rules.keys() != by_id.keys():
        raise ValueError("Feedback rules and question IDs do not match.")
    for qid, rubric in rules.items():
        if rubric["topic"] != by_id[qid]["topic"] or not rubric["checks"]:
            raise ValueError(f"Feedback rules do not match the topic for {qid}.")
        entries = rubric["checks"] + rubric.get("risks", [])
        if len({entry["id"] for entry in entries}) != len(entries):
            raise ValueError(f"Feedback rules for {qid} have duplicate IDs.")
        checks = {entry["id"] for entry in rubric["checks"]}
        for entry in entries:
            cues = entry.get("cues", [])
            number = entry.get("wrong_number")
            patterns = entry.get("patterns", [])
            if any(not group or not all(group) for group in cues) or not (cues or patterns or number):
                raise ValueError(f"Feedback rules for {qid} have empty evidence cues.")
            if any(re.compile(pattern).search("") is not None for pattern in patterns):
                raise ValueError(f"Feedback rule for {qid} can match empty evidence.")
            if any(not group or not all(group) for group in entry.get("required_evidence", [])):
                raise ValueError(f"Feedback rules for {qid} have empty required evidence.")
            if number and (entry["id"] in checks or "value" not in re.compile(number["pattern"]).groupindex):
                raise ValueError(f"Invalid wrong-number risk for {qid}.")
            if not set(entry.get("invalidates", [])) <= checks:
                raise ValueError(f"Feedback risk for {qid} refers to an unknown check.")
    return FeedbackEngine(by_id, rules)


def read_expanded_practice(directory, original_questions):
    """Load practice Markdown from its dedicated directory."""
    roles = {row["question_id"].rsplit("-", 1)[0]: (row["role_id"], row["role"])
             for row in original_questions}
    for path in sorted(directory.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        blocks = list(PRACTICE_HEADING.finditer(text))
        if not blocks or len(blocks) != len(re.findall(r"^## ", text, re.MULTILINE)):
            raise ValueError(f"Invalid practice question headings in {path.name}.")
        for index, heading in enumerate(blocks):
            question_id, category, topic = heading.groups()
            end = blocks[index + 1].start() if index + 1 < len(blocks) else len(text)
            sections = re.split(r"^### (.+)$", text[heading.end():end], flags=re.MULTILINE)[1:]
            fields = {label: value.strip() for label, value in zip(sections[::2], sections[1::2], strict=True)}
            candidates = [label for label in fields if label.startswith("Candidate reply · ")]
            if len(candidates) != 1 or set(fields) != {"Question", "Sample answer", "Feedback", *candidates}:
                raise ValueError(f"Invalid practice sections for {question_id}.")
            if not all(fields.values()):
                raise ValueError(f"Empty practice section for {question_id}.")
            role_id, role = roles[question_id.rsplit("-", 1)[0]]
            yield {
                "question_id": question_id, "role_id": role_id, "role": role, "split": "train",
                "category": category.lower(), "topic": topic, "question": fields["Question"],
                "answer": fields["Sample answer"], "candidate_reply": fields[candidates[0]],
                "candidate_level": candidates[0].removeprefix("Candidate reply · ").lower(),
            }


@dataclass(frozen=True)
class FeedbackEngine:
    questions: dict
    rules: dict

    def assess(self, question_id, answer, *, discussion=False):
        """Return coaching and literal evidence. The current question ID comes from practice mode."""
        if question_id not in self.questions:
            raise ValueError(f"Unknown interview question ID: {question_id}")
        answer = answer.strip()
        row = self.questions[question_id]
        rubric = self.rules[question_id]
        criteria = row.get("answer_criteria") or "។ ".join(rule["note"] for rule in rubric["checks"]) + "។"
        result = {"question_id": question_id, "role": row["role"], "topic": row["topic"],
                  "question": row["question"], "answer_criteria": criteria}
        if not answer or not any(char.isalnum() for char in answer):
            return {**result, "status": "answer_needed", "evidence": [], "matched_checks": [],
                    "unconfirmed_checks": [rule["id"] for rule in rubric["checks"]],
                    "feedback": "សូមវាយចម្លើយរបស់អ្នកសិន ដើម្បីទទួលបានមតិកែលម្អ។"}

        segments = clauses(answer)
        risks = [(rule, match) for rule in rubric.get("risks", []) if (match := find_match(rule, segments))]
        if question_id.startswith("V3-") and not any(rule["id"] == "broad_personal_data_disclosure" for rule, _ in risks):
            if disclosure := public_disclosure(segments):
                disclosure = Match(disclosure.key, disclosure.quote, rubric.get("privacy_correction", disclosure.note))
                risks.append(({}, disclosure))
        invalidated = {key for rule, _ in risks for key in rule.get("invalidates", [])}
        strengths = [match for rule in rubric["checks"]
                     if rule["id"] not in invalidated and (match := find_match(rule, segments))]
        matched_keys = {match.key for match in strengths}
        missing = [rule for rule in rubric["checks"] if rule["id"] not in matched_keys]
        guidance = ""
        if missing:
            guidance = (missing[0].get("discussion") if discussion else None) or missing[0]["advice"]
        evidence = []

        if risks:
            feedback_parts = []
            if strengths:
                strength = strengths[0]
                evidence.append({"kind": "recognized_detail", **asdict(strength)})
                feedback_parts.append(f"អ្នកបានលើកពី{strength.note}។")
            shown_quotes, shown_notes = set(), set()
            for _, risk in risks:
                evidence.append({"kind": "concern", **asdict(risk)})
                quote = excerpt(risk.quote)
                if quote not in shown_quotes:
                    feedback_parts.append(f"អ្នកនិយាយថា «{quote}»។")
                    shown_quotes.add(quote)
                if risk.note not in shown_notes:
                    feedback_parts.append(risk.note)
                    shown_notes.add(risk.note)
            feedback = " ".join(feedback_parts)
            status = "needs_correction"
        elif strengths:
            strength = strengths[0]
            quote = strength.quote
            evidence.extend({"kind": "recognized_detail", **asdict(match)} for match in strengths)
            feedback = f"ឃ្លា «{quote}» បង្ហាញថាអ្នកបានលើកពី{strength.note}។"
            if len(strengths) > 1:
                other_details = " និង".join(match.note for match in strengths[1:])
                feedback += f" អ្នកក៏បានលើកពី{other_details}។"
            if missing:
                feedback += " " + guidance
            else:
                feedback += " " + rubric.get("follow_up", "អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗនៃសំណួរនេះ។")
            status = "coaching"
        else:
            quote = excerpt(segments[0][0] if segments else answer)
            evidence.append({"kind": "candidate_excerpt", "quote": quote})
            feedback = f"ក្នុងចម្លើយ អ្នកនិយាយថា «{quote}»។ {guidance}"
            status = "needs_detail"
        return {**result, "status": status, "evidence": evidence,
                "matched_checks": [match.key for match in strengths],
                "unconfirmed_checks": [rule["id"] for rule in missing], "feedback": feedback}


@lru_cache(maxsize=1)
def _default_engine():
    return load_feedback_engine()


@lru_cache(maxsize=1)
def load_v3_practice_engine():
    original = load_feedback_engine(V3_QUESTION_BANK, V3_RUBRICS, split="train")
    expansion = list(read_expanded_practice(V3_EXPANSION, original.questions.values()))
    rules = json.loads(V3_EXPANSION_RUBRICS.read_text(encoding="utf-8"))
    from .voice_bank import career_cards
    questions = [*original.questions.values(), *expansion]
    additions = list(career_cards(questions))
    for row, rubric in additions:
        questions.append(row)
        rules[row["question_id"]] = rubric
    return build_feedback_engine(questions, {**original.rules, **rules})


def assess_answer(question_id, answer):
    """Call from Sampheas-AI's practice screen after the candidate submits their answer."""
    return _default_engine().assess(question_id, answer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question_id", help="The question ID selected in practice mode, e.g. DA-007")
    parser.add_argument("candidate_answer", nargs="?", help="Omit to answer the question interactively")
    args = parser.parse_args()
    try:
        engine = _default_engine()
        if args.question_id not in engine.questions:
            raise ValueError(f"Unknown interview question ID: {args.question_id}")
        if args.candidate_answer is None:
            print(engine.questions[args.question_id]["question"])
            answer = input("ចម្លើយរបស់អ្នក៖ ")
            print(engine.assess(args.question_id, answer)["feedback"])
        else:
            result = engine.assess(args.question_id, args.candidate_answer)
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
