"""Match a candidate's typed career to the roles in the interview guide."""

import re
from difflib import SequenceMatcher

from sampheas_ai.feedback import normalize


ALIASES = {
    "junior_data_analyst": ("អ្នកវិភាគទិន្នន័យ", "វិភាគទិន្នន័យ", "data analyst"),
    "customer_service": ("សេវាអតិថិជន", "សេវាកម្មអតិថិជន", "customer support"),
    "accountant": ("គណនេយ្យ", "accounting"),
    "business_reporting_assistant": ("របាយការណ៍អាជីវកម្ម", "business reporting"),
    "marketing_data_assistant": ("ទិន្នន័យទីផ្សារ", "marketing data"),
    "financial_reporting_assistant": ("របាយការណ៍ហិរញ្ញវត្ថុ", "financial reporting"),
    "inventory_data_assistant": ("ទិន្នន័យស្តុក", "inventory data"),
    "hr_reporting_assistant": ("របាយការណ៍ធនធានមនុស្ស", "hr reporting"),
    "customer_service_data_assistant": ("ទិន្នន័យសេវាអតិថិជន", "ទិន្នន័យសេវាកម្មអតិថិជន", "customer service data"),
    "data_quality_assistant": ("គុណភាពទិន្នន័យ", "data quality"),
    "operations_data_assistant": ("ទិន្នន័យប្រតិបត្តិការ", "operations data"),
    "research_data_assistant": ("ទិន្នន័យស្រាវជ្រាវ", "research data"),
    "hr_assistant": ("ធនធានមនុស្ស", "hr", "human resources"),
    "warehouse_assistant": ("បុគ្គលិកឃាំង", "ការងារឃ្លាំង", "បុគ្គលិកផ្នែកឃ្លាំង", "បុគ្គលិកស្តុក"),
    "digital_marketing_assistant": ("ទីផ្សារឌីជីថល", "digital marketing"),
    "it_support_staff": ("ជំនួយបច្ចេកទេស", "ជំនួយផ្នែកបច្ចេកទេស", "គាំទ្របច្ចេកទេស",
                         "គាំទ្រ it", "it support", "help desk"),
    "data_scientist": ("វិទ្យាសាស្ត្រទិន្នន័យ", "data science"),
}
SHORT_TITLES = {
    "warehouse_assistant": ("ឃ្លាំង", "ឃាំង", "ឃ្លង", "ផ្នែកឃ្លាំង", "ផ្នែកឃាំង", "warehouse"),
}
KHMER = re.compile(r"[\u1780-\u17d3]")
MISPLACED_SUBSCRIPT = re.compile(r"([\u17b6-\u17c5][\u17c6-\u17c8]*)(\u17d2[\u1780-\u17a2])")
CAREER_REQUEST = re.compile(
    r"ចង់ដាក់ពាក្យ(?:ធ្វើការ)?(?:ជា|ផ្នែក|ខាង)?|ចង់ធ្វើ(?:ការ)?(?:ជា|ផ្នែក|ខាង)?|"
    r"(?:ត្រៀម|ចង់)សម្ភាសន៍?(?:សម្រាប់(?:មុខតំណែង)?|ផ្នែក|ជា)?|"
    r"ចង់ហាត់(?:សម្ភាសន៍)?(?:សម្រាប់(?:មុខតំណែង)?|ផ្នែក|ជា)?"
)
CAREER_INTRO = re.compile(r"^(?:ខ្ញុំ)?(?:(?:ដាក់ពាក្យ|ធ្វើការ)(?:ជា|ផ្នែក|ខាង)|ជា)")
CAREER_REASON = re.compile(r"ព្រោះ|ដោយសារ|ដើម្បី")
CAREER_CHOICE = re.compile(r"ឬ|និង|(?<![a-z0-9])(?:or|and)(?![a-z0-9])")
TITLE_START = re.compile(
    r"(?:មុខតំណែង|តំណែង|តួនាទី|មុខរបរ|អាជីព|ការងារ|សម្រាប់|ខាងផ្នែក|ចង់ក្លាយជា|"
    r"ចង់ធ្វើជា|សម្ភាសន៍?|ដាក់ពាក្យ|ខ្ញុំជ្រើសរើស)(?:ជា|ផ្នែក|គឺ)?"
)
TITLE_END = re.compile(r"(?:នេះ|មួយនេះ|បានទេ|ផង|សិន|សូមជួយ.*|នៅក្រុមហ៊ុន.*|នៅធនាគារ.*|បាទ|ចាស|អរគុណ)+$")


def normalize_title(text):
    text = re.sub(r"[-_]+", " ", normalize(text))
    text = re.sub(r"(?<=[\u1780-\u17d3])\s+(?=[\u1780-\u17d3])", "", text)
    return MISPLACED_SUBSCRIPT.sub(r"\2\1", text).replace("ំា", "ាំ")


def matching_careers(text, roles):
    text = CAREER_REASON.split(normalize_title(text), maxsplit=1)[0]
    choices = []
    for option in CAREER_CHOICE.split(text):
        target = CAREER_REQUEST.split(option)[-1]
        target = CAREER_INTRO.sub("", target.strip())
        matches = match_career_title(target, roles)
        if not matches:
            return []
        choices.extend(matches)
    selected_ids = {role["id"] for role in choices}
    return [role for role in roles if role["id"] in selected_ids]


def match_career_title(text, roles):
    candidate = re.split(r"[។!?,;]", text, maxsplit=1)[0].strip(" «»\"")
    short = [role for role in roles
             if candidate in SHORT_TITLES.get(role["id"], ())]
    if short:
        return short
    full_title_ids = set()
    matches = set()
    for role in roles:
        titles = (role["khmer"], role["label"], *ALIASES.get(role["id"], ()))
        for title in titles:
            phrase = normalize_title(title)
            if phrase == candidate:
                full_title_ids.add(role["id"])
            left = r"(?<![a-z0-9])" if phrase[0].isascii() else ""
            right = r"(?![a-z0-9])" if phrase[-1].isascii() else ""
            for match in re.finditer(left + re.escape(phrase) + right, candidate):
                matches.add((match.start(), match.end(), role["id"]))

    if full_title_ids:
        return [role for role in roles if role["id"] in full_title_ids]

    # A longer title can contain another role, as in “HR Reporting Assistant”.
    # Separate mentions stay distinct so the chatbot can ask which one to use.
    role_ids = {
        role_id for start, end, role_id in matches
        if not any(other_start <= start and end <= other_end and (other_start, other_end) != (start, end)
                   for other_start, other_end, _ in matches)
    }
    exact = [role for role in roles if role["id"] in role_ids]
    if len(exact) > 1:
        return exact

    # Strip request language only at explicit title boundaries. Keep the
    # original when a marker is part of a job name or no closer title exists.
    focus = TITLE_START.split(candidate)[-1].strip(' ៖:«»"')
    focus = TITLE_END.sub("", focus).strip(' «»"')
    if focus and focus != candidate:
        likely = similar_khmer_careers(focus, roles)
        if likely:
            return likely
        if not exact:
            short = [role for role in roles if focus in SHORT_TITLES.get(role["id"], ())]
            if short:
                return short
    return similar_khmer_careers(candidate, roles) or exact


def similar_khmer_careers(candidate, roles):
    if not 5 <= len(candidate) <= 60 or not KHMER.search(candidate):
        return []

    scores = []
    for role in roles:
        titles = (role["khmer"], *ALIASES.get(role["id"], ()), *SHORT_TITLES.get(role["id"], ()))
        score = max(SequenceMatcher(None, candidate, normalize_title(title), autojunk=False).ratio()
                    for title in titles if KHMER.search(title))
        if score >= 0.875:
            scores.append((score, role))

    best_score = max((score for score, _ in scores), default=0)
    return [role for score, role in scores if best_score - score < 0.05]
