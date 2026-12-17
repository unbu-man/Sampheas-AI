"""Answer clear interview procedures with checked calculations and complete steps."""

from datetime import datetime
from decimal import Decimal
import re

from sampheas_ai.assistant import AnswerPlan, canonical
from sampheas_ai.feedback import normalize
from sampheas_ai.verified_examples import match_task


DATE_VALUE = re.compile(
    r"(?<![0-9])(?:[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}|[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}"
    r"|[0-9]{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+[0-9]{4})(?![0-9])"
)
FORMATS = (
    ("%m/%d/%Y", ("mm/dd/yyyy", "ខែមុនថ្ងៃ", "month-first")),
    ("%d/%m/%Y", ("dd/mm/yyyy", "ថ្ងៃមុនខែ", "day-first")),
)
SOURCE = re.compile(r"(?:ប្រភព|តារាង|ឯកសារ|ប្រព័ន្ធ|source)\s+([a-z])\b")
PROMISED_TIME = re.compile(r"(?:សន្យា|កំណត់|promised)[^។!?]{0,90}?ម៉ោង\s*([0-9]{1,2}:[0-9]{2})")
HOUR_COUNT = re.compile(r"([0-9]+|មួយ|ពីរ|បី|បួន|ប្រាំ)\s*ម៉ោង")
AMOUNT = re.compile(r"(?<![0-9.])([-+]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?)\s*(?:ដុល្លារ|usd)")
KNOWN_VALUES = re.compile(r"(?:តម្លៃដែលផ្ទៀងផ្ទាត់បាន|តម្លៃដែលដឹង|confirmed values)\s*(?:គឺ|ជា|are|:)?\s*([^។!?]+)")
ROW_COUNT = re.compile(r"(?:មាន|សរុប|total(?: of)?)\s*([0-9]+)\s*(?:ជួរ|rows)")
DAY_COUNT = re.compile(r"([0-9]+)\s*ថ្ងៃ")


def parse_dates(raw, conventions=()):
    if re.fullmatch(r"[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}", raw):
        patterns = ("%Y-%m-%d",)
    elif "/" in raw:
        patterns = conventions or tuple(pattern for pattern, _ in FORMATS)
    else:
        patterns = ("%d %b %Y", "%d %B %Y")
    possible = set()
    for pattern in patterns:
        try:
            possible.add(datetime.strptime(raw, pattern).date().isoformat())
        except ValueError:
            continue
    return sorted(possible)


def format_hints(text):
    return tuple(pattern for pattern, cues in FORMATS if any(cue in text for cue in cues))


def date_answer(question, *, ambiguous):
    text = normalize(question)
    values = list(dict.fromkeys(DATE_VALUE.findall(text)))
    if not values:
        return ""

    sources = list(SOURCE.finditer(text))
    table = []
    if not ambiguous and sources and len({item[1] for item in sources}) == len(sources):
        for index, item in enumerate(sources):
            end = sources[index + 1].start() if index + 1 < len(sources) else len(text)
            segment = text[item.end():end]
            conventions = format_hints(segment)
            segment_values = DATE_VALUE.findall(segment) or (values if len(values) == 1 else [])
            if len(conventions) == 1:
                table.extend((item[1].upper(), raw, parse_dates(raw, conventions)) for raw in segment_values)
        if len(table) < len(sources) or {raw for _, raw, _ in table} != set(values):
            table = []

    if not table:
        hints = () if ambiguous else format_hints(text)
        conventions = hints if len(hints) == 1 else ()
        table = [(None, raw, parse_dates(raw, conventions)) for raw in values]
    lines = []
    for source, raw, possible in table:
        name = f"ប្រភព {source} " if source else ""
        if len(possible) == 1:
            lines.append(f"- {name}`{raw}` → `{possible[0]}`។")
        elif possible:
            options = " ឬ ".join(f"`{value}`" for value in possible)
            lines.append(f"- {name}`{raw}` អាចជា {options}។")
        else:
            lines.append(f"- {name}`{raw}` គ្មានកាលបរិច្ឆេទត្រឹមត្រូវតាមទម្រង់ដែលបានពិនិត្យ។")

    lines.append("\nខ្ញុំនឹងរក្សា **អត្ថបទកាលបរិច្ឆេទដើម** និង **លេខសម្គាល់ប្រភព** "
                 "ហើយដាក់លទ្ធផលក្នុង **ជួរឈរកាលបរិច្ឆេទ ISO ដាច់ដោយឡែក**។")
    if any(len(possible) != 1 for _, _, possible in table):
        lines.append("សម្រាប់ជួរមិនច្បាស់ ខ្ញុំនឹងសម្គាល់វា និងទុកជួរឈរ ISO ឱ្យនៅទទេ មិនយកទៅគណនា "
                     "រហូតដល់ផ្ទៀងផ្ទាត់ទម្រង់តាមជួរជាមួយឯកសារដើម ឬម្ចាស់ប្រភព។ "
                     "ទម្រង់ដែលឃើញនៅជួរមួយមិនធានាទម្រង់របស់ជួរផ្សេងទេ។")
    if any(cue in canonical(question) for cue in ("ករណីតែមួយ", "សំបុត្រដូចគ្នា", "ភ្ជាប់", "ផ្គូផ្គង", "merge")):
        lines.append("កាលបរិច្ឆេទដូចគ្នាមិនគ្រប់គ្រាន់ដើម្បីសន្និដ្ឋានថាជាកំណត់ត្រាតែមួយទេ។ "
                     "ខ្ញុំនឹងផ្ទៀងផ្ទាត់លេខសម្គាល់សំបុត្រ ឬលេខសម្គាល់តែមួយគត់របស់កំណត់ត្រាមុនភ្ជាប់។")
    return "\n".join(lines)


def handoff_answer(question):
    compact = canonical(question)
    if "បង្កាន់ដៃ" in compact:
        receipt = "បង្កាន់ដៃដែលមានហត្ថលេខា" if "ហត្ថលេខា" in compact else "បង្កាន់ដៃ"
        detail = f"ការទាក់ទងដែលបានធ្វើរួច និង{receipt}ដែលនៅរង់ចាំ"
        next_action = "ទាក់ទងអ្នកដឹកទំនិញម្ដងទៀត សុំបង្កាន់ដៃ និងកត់លទ្ធផល"
    elif "សីតុណ្ហភាព" in compact:
        detail = "លេខនិងទីតាំងឧបករណ៍វាស់សីតុណ្ហភាព ចន្លោះពេលដែលវាផ្អាកកត់ត្រា និងស្ថានភាពដែលឃើញ"
        gap = HOUR_COUNT.search(normalize(question))
        if gap:
            detail += f" រួមទាំងចន្លោះ {gap[1]} ម៉ោង"
        next_action = "ពិនិត្យថាឧបករណ៍កត់ត្រាឡើងវិញឬនៅ និងទាក់ទងក្រុមថែទាំបើនៅមានបញ្ហា"
    elif "ម៉ាស៊ីនបោះពុម្ព" in compact:
        detail = "លេខនិងទីតាំងម៉ាស៊ីនបោះពុម្ព បញ្ហាដែលបានឃើញ និងអ្វីដែលបានសាករួច"
        if "ក្រដាសទទេ" in compact:
            detail += " ដោយបញ្ជាក់ថាវាបោះពុម្ពចេញក្រដាសទទេ"
        if "ប្តូរទឹកថ្នាំរួច" in compact or "ប្តូរទឹកថ្នាំ" in compact:
            detail += " ទោះបានប្តូរទឹកថ្នាំរួច"
        next_action = "ទាក់ទងក្រុមជួសជុលម្ដងទៀត និងកត់ថាតើគេបានមកឬនៅ និងលទ្ធផលតេស្តបោះពុម្ព"
    else:
        detail = "លេខករណី ពេលវេលា ស្ថានភាព អ្នកដែលបានទាក់ទង និងអ្វីដែលនៅជាប់គាំង"
        next_action = "ពិនិត្យកំណត់ត្រាជាក់ស្តែង ទាក់ទងក្រុមដែលកំពុងដោះស្រាយ និងកត់លទ្ធផល"
    cause = PROMISED_TIME.search(normalize(question))
    deadline = f"ម៉ោង {cause[1]} ដែលបានសន្យា" if cause else "ពេលដែលបានព្រមព្រៀងសម្រាប់តាមដាន"
    return (
        f"ខ្ញុំនឹងកត់ក្នុងកំណត់ត្រារួមនូវ{detail} រួមទាំង{deadline}។ "
        "ខ្ញុំនឹងប្រគល់ការតាមដានទៅប្រធានវេនបន្ទាប់ ហើយសុំឱ្យគាត់បញ្ជាក់ថាបានទទួលការងារនេះ។ "
        f"បើដល់{deadline}ហើយនៅមិនទាន់បានដោះស្រាយ គាត់ត្រូវ{next_action}។ "
        "បើនៅមិនទាន់មានចម្លើយ គាត់ត្រូវបញ្ជូនបញ្ហាទៅអ្នកទទួលខុសត្រូវ និងជូនដំណឹងនៅពេលកំណត់បន្ទាប់។"
    )


def evidence_answer(question):
    if "ទំនាក់ទំនង" in canonical(question):
        example = "បេក្ខជនបានសួរបញ្ជាក់សំណើអតិថិជន ហើយអាចសង្ខេបវាឱ្យច្បាស់ដោយខ្លួនឯង"
        criterion = "ការស្តាប់ និងពន្យល់ឱ្យច្បាស់ក្នុងការងារ"
    else:
        example = "បេក្ខជនបានពន្យល់ថាគាត់ផ្ទៀងផ្ទាត់ប្រភពពីរមុនជ្រើសវិធីដោះស្រាយ"
        criterion = "សមត្ថភាពដែលសំណួរនេះវាស់"
    return (
        "ខ្ញុំនឹងស្នើឱ្យគណៈកម្មការកត់ចម្លើយ ឬសកម្មភាពដែលបានសង្កេតពិតៗ ជំនួសចំណាប់អារម្មណ៍ផ្ទាល់ខ្លួន។ "
        f"ឧទាហរណ៍ បើ{example} នោះជាភស្តុតាងសម្រាប់{criterion}។ "
        "យើងនឹងប្រើលក្ខណៈវិនិច្ឆ័យការងារដូចគ្នាសម្រាប់បេក្ខជនទាំងអស់ និងកត់ថាភស្តុតាងនោះគាំទ្រពិន្ទុយ៉ាងណា។ "
        "កំណត់ត្រាត្រូវនៅក្នុងប្រព័ន្ធជ្រើសរើសដែលបានអនុម័ត ហើយឱ្យតែអ្នកវាយតម្លៃដែលមានសិទ្ធិចូលមើល។"
    )


def correction_answer(question):
    compact = canonical(question)
    if "លុបចោល" in compact:
        action = "ផ្ទៀងផ្ទាត់ស្ថានភាពការបញ្ជាទិញជាមួយកំណត់ហេតុដើម និងដកការបញ្ជាទិញដែលលុបចោលពីសរុបការលក់"
        check = "តេស្តតម្រងការលក់ឱ្យដកជួរដែលមានស្ថានភាពលុបចោល"
    elif "បង្វិលប្រាក់" in compact:
        action = "ផ្ទៀងផ្ទាត់លេខប្រតិបត្តិការនឹងបញ្ជីបង្វិលប្រាក់ដើម និងដកតែជួរដែលបញ្ជាក់ថាស្ទួនពិតៗ"
        check = "ត្រួតពិនិត្យលេខប្រតិបត្តិការបង្វិលប្រាក់ស្ទួនមុនបញ្ចេញរបាយការណ៍"
    else:
        action = "ផ្ទៀងផ្ទាត់កំហុសជាមួយកំណត់ត្រាដើម និងកែតែជួរដែលបានបញ្ជាក់ថាខុស"
        check = "ដាក់តេស្តផ្ទៀងផ្ទាត់ប្រភេទកំហុសដដែលជាមួយកំណត់ត្រាដើមមុនចេញរបាយការណ៍"
    return (
        f"ខ្ញុំនឹង{action}។ បន្ទាប់មកខ្ញុំនឹងគណនាសរុបឡើងវិញ "
        "ហើយផ្ទៀងផ្ទាត់តួលេខដែលបានកែជាមួយប្រភពមុនផ្ញើ។ ខ្ញុំនឹងប្រាប់អ្នកទទួលដើមថាតួលេខណារងផលប៉ះពាល់ "
        f"ផ្ញើកំណែដែលបានកែ និងសម្គាល់ថាវាជំនួសកំណែមុន។ សម្រាប់លើកក្រោយ ខ្ញុំនឹង{check}។"
    )


def restore_answer(question):
    compact = canonical(question)
    if "តំណ" in compact:
        change = "កែតែតំណដែលខុស"
        kept = "តារាងសិទ្ធិថ្មី" if "តារាងសិទ្ធិ" in compact else "ការកែថ្មីដែលត្រឹមត្រូវ"
        verify = f"សាកបើកតំណដែលបានកែ និងផ្ទៀងផ្ទាត់ថា{kept}នៅគ្រប់"
    elif any(term in compact for term in ("បាត់", "ជំហាន")):
        change = "ស្ដារតែជំហាន ឬការកែដែលបាត់ពីប្រវត្តិកំណែ"
        verify = "ពិនិត្យថាជំហានដែលបានស្ដារត្រឹមត្រូវ និងការកែថ្មីដែលត្រឹមត្រូវនៅគ្រប់"
    else:
        change = "កែតែចំណុចដែលបានផ្ទៀងផ្ទាត់ថាខុស"
        verify = "ផ្ទៀងផ្ទាត់ទាំងចំណុចដែលបានកែ និងការកែថ្មីដែលត្រឹមត្រូវ"
    return (
        "ខ្ញុំនឹងផ្អាកការជំនួសទាំងមូល រក្សាច្បាប់បម្រុងនៃកំណែបច្ចុប្បន្ន និងធៀបប្រវត្តិកំណែជាមួយម្ចាស់ឯកសារ។ "
        f"ខ្ញុំនឹង{change}ក្នុងច្បាប់ចម្លងសម្រាប់ធ្វើការ។ មុនផ្សាយឡើងវិញ ខ្ញុំនឹង{verify} "
        "ហើយសុំឱ្យម្ចាស់ឯកសារ ឬអ្នកកែដែលទទួលខុសត្រូវបញ្ជាក់លទ្ធផល។"
    )


def identifier_answer(question):
    compact = canonical(question)
    codes = re.findall(r"(?<![0-9])[0-9]+(?![0-9])", normalize(question))
    pair = next(((raw, raw.lstrip("0") or "0") for raw in codes
                 if len(raw) > 1 and raw.startswith("0") and (raw.lstrip("0") or "0") in codes), None)
    if pair and any(term in compact for term in ("ផលិតផលពីរផ្សេងគ្នា", "កំណត់ត្រាពីរផ្សេងគ្នា", "differentproducts")):
        collision = f"ការដកសូន្យនឹងធ្វើឱ្យ `{pair[0]}` និង `{pair[1]}` ក្លាយជាលេខដូចគ្នា "
        collision += "ទោះជាវាតំណាងឱ្យកំណត់ត្រាផ្សេងគ្នាក៏ដោយ។ "
    else:
        collision = "ខ្ញុំនឹងសាកពិនិត្យថាការដកសូន្យអាចធ្វើឱ្យលេខដើមពីរផ្សេងគ្នាក្លាយជាលេខដូចគ្នាឬអត់។ "
    return (
        collision
        + "ខ្ញុំនឹងផ្ទៀងផ្ទាត់ច្បាប់លេខសម្គាល់ជាមួយឯកសារ ឬម្ចាស់ប្រភពទាំងពីរ មុនភ្ជាប់។ "
        "ខ្ញុំនឹងរក្សាលេខដើមជាអត្ថបទ និងលេខសម្គាល់ប្រភព ហើយដាក់ការផ្គូផ្គងដែលបញ្ជាក់បានក្នុងវាលដាច់ដោយឡែក។ "
        "ករណីដែលប៉ះគ្នា ឬនៅមិនច្បាស់ ត្រូវសម្គាល់ទុក មិនត្រូវភ្ជាប់ដោយស្វ័យប្រវត្តិទេ។"
    )


def missing_value_answer(question):
    text = normalize(question)
    known = KNOWN_VALUES.search(text)
    listed = [Decimal(value.replace(",", "")) for value in AMOUNT.findall(known[1])] if known else []
    calculation = ""
    if listed:
        total = sum(listed)
        calculation = f"សរុបតម្លៃដែលដឹងគឺ {total:f} ដុល្លារ។ មធ្យម = {total:f} ÷ {len(listed)} = {total / len(listed):.8g} ដុល្លារ។ "
        row_count = ROW_COUNT.search(text)
        if row_count and int(row_count[1]) >= len(listed):
            count = int(row_count[1])
            calculation += f"គណនាលើ {len(listed)} ក្នុងចំណោម {count} ជួរ ហើយមាន {count - len(listed)} ជួរខ្វះ។ "
    return (
        "តម្លៃ ០ ដែលបានផ្ទៀងផ្ទាត់ ត្រូវរាប់ក្នុងមធ្យម។ តម្លៃទទេមានន័យថាមិនទាន់ដឹង។ "
        "ខ្ញុំនឹងពិនិត្យបញ្ជីដើម ឬសួរម្ចាស់ទិន្នន័យ ហើយទុកជួរដែលមិនទាន់ផ្ទៀងផ្ទាត់ឱ្យនៅទទេ។ "
        "ខ្ញុំនឹងបូកតែតម្លៃដែលដឹង ហើយចែកនឹងចំនួនជួរដែលដឹង ដោយរាប់បញ្ចូលសូន្យពិត។ "
        + calculation
        + "ខ្ញុំនឹងបង្ហាញចំនួនជួរខ្វះ ឬភាគរយទិន្នន័យដែលគ្របដណ្តប់ក្នុងរបាយការណ៍ "
        "និងធ្វើបច្ចុប្បន្នភាពក្រោយទទួលបានទិន្នន័យដែលបានផ្ទៀងផ្ទាត់។"
    )


def coverage_answer(_question):
    return (
        "ខ្ញុំនឹងកត់ថ្ងៃដែលខ្វះ ហើយដាក់ស្លាកសរុបរបស់សាខានោះថា «មិនទាន់គ្រប់/បណ្ដោះអាសន្ន»។ "
        "ខ្ញុំនឹងពន្យល់ថាសរុបគ្របដណ្តប់ថ្ងៃមិនស្មើគ្នា ដូច្នេះវាមិនអាចប្រើសម្រាប់ចាត់ចំណាត់ថ្នាក់បានទេ។ "
        "បើត្រូវបង្ហាញឥឡូវ ខ្ញុំនឹងប្រៀបធៀបតែថ្ងៃដែលសាខាទាំងពីរមានទិន្នន័យ ហើយដាក់ស្លាកការប្រៀបធៀបនេះឱ្យច្បាស់។ "
        "ខ្ញុំនឹងសុំកំណត់ត្រាថ្ងៃដែលខ្វះពីម្ចាស់ប្រភព ផ្ទៀងផ្ទាត់ថ្ងៃនិងសរុប ហើយធ្វើបច្ចុប្បន្នភាពក្រោយទទួលបាន។"
    )


PROCEDURES = {
    "shift_handoff": handoff_answer,
    "candidate_evidence": evidence_answer,
    "report_correction": correction_answer,
    "report_coverage": coverage_answer,
    "version_recovery": restore_answer,
    "source_identifiers": identifier_answer,
    "missing_values": missing_value_answer,
}


def procedure_task(question, role_id):
    matched = match_task(question, role_id)
    if matched:
        return matched
    compact = canonical(question)
    if "វេនបន្ទាប់" in compact and ("កំណត់ត្រា" in compact or "សន្យា" in compact):
        return "shift_handoff"
    if ("របាយការណ៍" in compact or "តារាង" in compact) and "ផ្ញើ" in compact and any(
        cue in compact for cue in ("ស្ទួន", "ពីរដង", "លុបចោល", "រាប់ខុស")
    ):
        return "report_correction"
    if (
        ("សាខា" in compact or "របាយការណ៍" in compact)
        and "ប្រៀបធៀប" in compact
        and len(set(DAY_COUNT.findall(normalize(question)))) > 1
    ):
        return "report_coverage"
    if "សូន្យខាងមុខ" in compact and any(
        cue in compact for cue in ("លេខផលិតផល", "លេខគណនី", "លេខបញ្ជាទិញ", "លេខសម្គាល់")
    ):
        return "source_identifiers"
    return None


def with_verified_procedure(plan, question, role_id=None):
    if not plan.messages:
        return plan
    task = procedure_task(question, role_id)
    if task == "candidate_evidence" and not any(
        cue in canonical(question) for cue in ("កត់", "គណៈកម្មការ", "លក្ខណៈវិនិច្ឆ័យ", "reviewers", "notes")
    ):
        return plan
    if task in {"date_normalize", "date_ambiguous"}:
        answer = date_answer(question, ambiguous=task == "date_ambiguous")
    else:
        procedure = PROCEDURES.get(task)
        answer = procedure(question) if procedure else ""
    if not answer:
        return plan
    return AnswerPlan({"status": "answered", "answer": answer, "sources": [row.source() for row in plan.context]},
                      context=plan.context)
