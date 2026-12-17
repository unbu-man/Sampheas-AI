"""Build career-specific practice rows and evidence checks from the Khmer cards."""
from collections import Counter, defaultdict
import csv
from pathlib import Path

ROOT = Path(__file__).parent
TARGETS = {"general": 8, "behavioral": 8, "technical": 14}
# Shared work skills are selected by relevance, not randomly at startup.
SKILLS = {
    "DA":"join code trend spike compare",
    "AC":"cutoff audit duplicate missing code",
    "HR":"privacy code duplicate missing date filter",
    "CS":"privacy missing duplicate audit filter",
    "WH":"duplicate missing code audit filter cutoff",
    "BR":"trend spike compare cutoff filter audit missing date code join",
    "MD":"trend spike compare privacy duplicate join filter missing code date",
    "FR":"cutoff audit compare date code duplicate spike trend privacy filter",
    "ID":"audit cutoff code duplicate spike missing join filter date trend",
    "HRR":"privacy duplicate audit cutoff code date join trend spike compare",
    "CSD":"privacy compare join spike trend duplicate filter audit date missing",
    "DQ":"missing duplicate audit date code filter join privacy trend spike",
    "OD":"cutoff spike join trend filter duplicate code missing date compare",
    "RD":"privacy code compare missing join audit duplicate filter date trend",
    "DM":"trend spike compare privacy date audit filter code duplicate missing",
    "IT":"privacy audit missing duplicate filter date spike compare trend code",
    "DS":"join compare date trend spike audit privacy missing duplicate code",
}

def cards(filename):
    with (ROOT/filename).open(encoding="utf-8", newline="") as stream:
        for parts in csv.reader(stream, delimiter="|"):
            if parts and not parts[0].startswith("#"):
                if len(parts) != 8 or not all(parts):
                    raise ValueError(f"Invalid interview card {parts[0]}")
                yield parts[0], parts[1:]


def career_cards(existing):
    templates = dict(cards("voice_topics.psv"))
    special = defaultdict(list)
    for code, fields in cards("voice_special.psv"):
        special[code].append(fields)
    originals = {row["question_id"]:row for row in existing}
    counts = Counter((r["role_id"], r["category"]) for r in existing)
    with (ROOT/"voice_roles.psv").open(encoding="utf-8",newline="") as stream:
        roles = list(csv.DictReader(stream, delimiter="|"))
    if len(roles)!=17 or {r["code"] for r in roles} != set(special) or set(special)!=set(SKILLS):
        raise ValueError("Expected cards for all 17 careers")
    for position, role in enumerate(roles):
        code = role["code"]
        ref = originals[f"V3-{code}-001"]
        for prefix, (category, target) in zip("gbt", TARGETS.items(), strict=True):
            needed = target - counts[ref["role_id"], category]
            if prefix == "t":
                chosen = [(380+i, f"special_{i}", card) for i,card in enumerate(special[code])]
                chosen += [(350+i, key, templates["t_"+key]) for i,key in enumerate(SKILLS[code].split())]
            else:
                start = 300 if prefix == "g" else 320
                pool = [(start+i,key,templates[key]) for i,key in enumerate(templates) if key.startswith(prefix+"_")]
                offset = position % len(pool)
                chosen = (pool[offset:]+pool[:offset])[:needed]
            if len(chosen) != needed:
                raise ValueError(f"Missing {category} cards for {code}")
            for index, key, card in chosen:
                qid = f"V3-{code}-{index}"
                topic = f"{code.lower()}_{key}"
                question, one, terms1, ask1, two, terms2, ask2 = [x.format(**role) for x in card]
                def step(name, action, terms, prompt):
                    return dict(id=name, note="ការ"+action, example="ខ្ញុំ"+action, advice=prompt, discussion=prompt,
                                cues=[t.split("+") for t in terms.split("/")])
                rubric = dict(topic=topic, checks=[step("first",one,terms1,ask1),step("second",two,terms2,ask2)])
                if key=="b_pressure":
                    rubric["risks"]=[dict(id="conceal",cues=[["ខ្ញុំលាក់"],["ខ្ញុំនឹងលាក់"],["យល់ព្រមលាក់"]],
                        note="រក្សាព័ត៌មានពិត ហើយរាយការណ៍ពីសំណើឱ្យលាក់បញ្ហាទៅអ្នកទទួលខុសត្រូវ។",
                        invalidates=["first"])]
                row = dict(question_id=qid,role_id=ref["role_id"],role=ref["role"],category=category,
                           scenario_family=topic,topic=topic,split="train",source="khmer_voice_practice",
                           review_status="pending_human_review",question=question,
                           answer=f"ខ្ញុំ{one}។ ខ្ញុំ{two}។")
                yield row,rubric
