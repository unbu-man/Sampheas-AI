"""Check explicit claims against the fixed V3 technical prompts, after model scoring.

Each entry belongs to one question, not an occupation. Never apply these
figures to arbitrary chatbot prompts or to another question for the same role.
"""
import re
from .feedback import affirmed, normalize

DIV = r"(?:/|÷|ចែក(?:នឹង|និង|ឱ្យ)?|ក្នុងចំណោម|លើ)"
PLUS = r"(?:បូក|\+|ថែម)"
MINUS = r"(?:ដក|[-−]|បន្ថយ)"
# Key, expected percentage and correction for the specific interview prompt.
RATES = {
    "BR-003": ("rate",85,"អត្រាសម្រេចគឺ ៤២៥ ÷ ៥០០ × ១០០ = ៨៥%។ នៅខ្វះ ៥០០ − ៤២៥ = ៧៥ ឯកតា។"),
    "MD-003": ("rate",5,"អត្រាទិញត្រូវយកអ្នកទិញចែកនឹងអ្នកទស្សនា។ ២០ ÷ ៤០០ × ១០០ = ៥%។"),
    "FR-003": ("margin",40,"ចំណេញដុលគឺ ២,០០០ − ១,២០០ = ៨០០ ដុល្លារ។ អត្រាចំណេញដុលគឺ ៨០០ ÷ ២,០០០ × ១០០ = ៤០%។"),
    "CSD-003": ("rate",12,"ករណីបើកឡើងវិញស្ថិតក្នុងករណីបិទទាំង ៥០។ អត្រាត្រឹមត្រូវគឺ ៦ ÷ ៥០ × ១០០ = ១២%។"),
}
# Require evidence independent of a correct final number. A rate alone
# cannot demonstrate that the candidate chose the right denominator.
PROOFS = {
    "MD-003": {"formula": rf"(?<!\d)20{DIV}(?:អ្នកទស្សនា)?400(?!\d)|អ្នកទិញ(?:20នាក់)?{DIV}អ្នក(?:ចូល)?ទស្សនា"},
    "CSD-003": {"denominator": rf"(?<!\d)6{DIV}(?:ករណី(?:ដែលបាន)?បិទ)?50(?!\d)|(?:ភាគបែង|បិទ).{{0,15}}50(?!\d)|{DIV}ករណី(?:ដែលបាន)?បិទ"},
    "FR-003": {"gross":r"(?<!\d)800(?!\d)", "denominator":rf"{DIV}(?:ចំណូល(?:លក់)?|2000(?!\d))|ភាគបែង.{{0,12}}(?:ចំណូល|2000)"},
    "BR-003": {"gap":r"(?<!\d)75(?![\d%])"},
    "OD-003": {"remaining":r"(?<!\d)10(?!\d)", "equation":rf"(?:18{PLUS}12|12{PLUS}18).{{0,13}}{MINUS}20"},
    "ID-003": {"receipts":rf"(?:60{PLUS}.{{0,12}}25|25{PLUS}60|(?<!\d)85(?!\d))",
               "movement":rf"{MINUS}.{{0,15}}38(?!\d)", "balance":r"(?<!\d)47(?!\d)"},
}
BAD_DIVISORS = {"MD-003":rf"400{DIV}20(?!\d)", "CSD-003":rf"(?:50{DIV}6|6{DIV}(?:56|44))(?!\d)",
                "FR-003":rf"(?:1200{DIV}2000|800{DIV}1200)(?!\d)", "BR-003":rf"500{DIV}425(?!\d)"}
BALANCES = {
    "OD-003": (10,20,"កិច្ចការ","វេនចាស់ ១៨ បូកថ្មី ១២ រួចដក ២០ ដែលបានបញ្ចប់។ នៅសល់ ១០ កិច្ចការ។"),
    "ID-003": (47,38,"ដុំ","ត្រូវដកទំនិញដែលបានបញ្ចេញ។ ស្តុកចុងថ្ងៃគឺ ៦០ + ២៥ − ៣៨ = ៤៧ ដុំ។"),
}

def check_claims(code, answer, result, rubric):
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", normalize(answer).replace(" ", ""))
    def yes(pattern):
        return next((m for m in re.finditer(pattern,text) if affirmed(text,*m.span())
                    and not text[:m.start()].endswith(("មិនមែន","មិនប្រើ","កុំប្រើ","មិនយក"))), None)
    def correction(reason):
        return dict(result, status="needs_correction", scope_outcome="material_error",
                    matched_checks=[], unconfirmed_checks=[c["id"] for c in rubric["checks"]],
                    evidence=[dict(kind="concern",key="contradiction",quote=answer,note=reason)], feedback=reason)
    if code == "DA-003" and yes(r"innerjoin|(?<!left)(?<!right)(?<!outer)(?<!cross)joinorder_items") and not yes(r"notexists|left(?:outer)?join|exceptselect"):
        return correction("INNER JOIN យកជួរដែលផ្គូផ្គងគ្នា។ ដើម្បីរកទំនិញគ្មានការបញ្ជាទិញ សូមប្រើ LEFT JOIN តាម product_id រួចច្រោះ WHERE order_items.product_id IS NULL ឬប្រើ NOT EXISTS តាមលេខកូដនេះ។")
    if code == "AC-003":
        postings = re.findall(r"(ឥណទាន|ឥណពន្ធ|credit|debit|សាច់ប្រាក់|cash|(?:គណនី|ប្រាក់)?ត្រូវទទួល|receivables?)",text)
        if len(postings)>=2 and not re.search(r"មិនមែន|កុំ|មិនត្រូវ",text):
            for i in range(0,len(postings)-1,2):
                pair = set(postings[i:i+2])
                if (pair & {"ឥណទាន","credit"} and pair & {"សាច់ប្រាក់","cash"}) or (
                    pair & {"ឥណពន្ធ","debit"} and any(re.search("ទទួល|receivable",x) for x in pair)):
                    return correction("ទិសឥណពន្ធនិងឥណទាននេះបញ្ច្រាសគ្នា។ កត់ឥណពន្ធសាច់ប្រាក់ ១២០ ដុល្លារ និងឥណទានគណនីត្រូវទទួល ១២០ ដុល្លារ។ បំណុលនៅសល់ ១៨០ ដុល្លារ។")
    if code == "DS-003":
        for name,definition in re.findall(r"(precision|recall)(.*?)(?=precision|recall|។|$)",text):
            denom = re.split(r"ក្នុងចំណោម|ចែកនឹង|ភាគបែង|/",definition)[-1]
            if "មិនមែន" in definition:continue
            if ((name=="precision" and re.match(r"(?:ចំនួន|ទំនិញ|ករណី|ដែល)*ខូច(?:ពិត|មែន)",denom))
                or (name=="recall" and re.match(r"(?:ចំនួន|ទំនិញ|ករណី|ដែល|ម៉ូដែល)*(?:ទាយ|សម្គាល់|ព្យាករ)",denom))
                or (name=="precision" and "tp+fn" in denom) or (name=="recall" and "tp+fp" in denom)):
                return correction("ភាគបែងរបស់រង្វាស់នេះខុស។ Precision = TP/(TP+FP) គិតក្នុងចំណោមអ្វីដែលម៉ូដែលទាយថាខូច។ Recall = TP/(TP+FN) គិតក្នុងចំណោមទំនិញខូចពិតទាំងអស់។")
    if code=="DM-003" and yes(r"(?:ព្រឹក.{0,22}(?:យប់|ល្ងាច)|(?:ម៉ោង|ពេល).{0,8}(?:ខុស|ផ្សេង)គ្នា|(?:ប្តូរ|កែ).{0,6}(?:ខ្លឹមសារ|ម៉ោង)|(?:ឈ្នះ|ជ្រើស|សម្រេច).{0,14}(?:ចុច|click))"):
        return correction("ការប្រៀបធៀបនេះមិនអាចបំបែកឥទ្ធិពលចំណងជើងបានទេ។ ចែកអ្នកទទួលដោយចៃដន្យ ផ្ញើនៅម៉ោងដូចគ្នា ប្រើខ្លឹមសារដដែល ប្តូរតែចំណងជើង ហើយធៀបចំនួនអ្នកបើកចែកនឹងចំនួនអ្នកទទួលក្នុងក្រុមនីមួយៗ។")
    if code=="IT-003" and yes(r"(?:សន្និដ្ឋាន|ប្រាកដ|ច្បាស់|ដឹងថា).{0,45}(?:ខូច|ដាច់)|(?:បណ្តាញ|រ៉ោតទ័រ|router).{0,15}(?:ខូច|ដាច់).{0,20}(?:ភ្លាម|ទាំងមូល|តែម្តង)"):
        return correction("មិនទាន់មានភស្តុតាងថាបណ្តាញទាំងមូលខូចទេ។ សាកឧបករណ៍មួយទៀតលើបណ្តាញដូចគ្នា។ ពិនិត្យថា Wi-Fi បើក និងឈ្មោះបណ្តាញត្រឹមត្រូវ។ បើប៉ះពាល់ច្រើនគ្រឿង ផ្ញើលទ្ធផលទៅក្រុមបណ្តាញ។")
    proofs = dict(PROOFS.get(code,{}))
    if code in RATES:
        key, rate, reason = RATES[code]
        rates = [float(m[1].replace(",",".")) for m in re.finditer(r"([0-9]+(?:[.,][0-9]+)?)(?:%|ភាគរយ)",text)
                 if affirmed(text,*m.span()) and not text[:m.start()].endswith("មិនមែន")]
        if yes(BAD_DIVISORS[code]) or (rates and rate not in rates):
            return correction(reason)
        if code=="BR-003" and (yes(r"(?:នៅខ្វះ|ខ្វះ|គម្លាត)(?:ចំនួន|គឺ)?(?!75(?!\d))\d+") or yes(r"(?:លើសគោលដៅ|លើសផែនការ)75")):
            return correction(reason)
        if rates: proofs[key]=rf"(?<![\d.,]){rate}(?:[.,]0+)?(?:%|ភាគរយ)"
    if code in BALANCES:
        expected,removed,unit,reason=BALANCES[code]
        totals=re.findall(r"(?:នៅសល់|ចុងថ្ងៃ|ប្រគល់|សល់|វេន(?:ក្រោយ|បន្ទាប់)ទទួល|=|ស្មើ)(?:គឺ|ចំនួន|បាន)?(\d+)(?:"+unit+"|។|$)",text)
        if code=="ID-003" and totals and totals[-1]=="85" and re.search("សិន|សរុបមុន|មុនបញ្ចេញ",text):
            totals=[]
        if yes(PLUS+str(removed)+r"(?!\d)") or (totals and int(totals[-1])!=expected and not yes(rf"(?<!\d){expected}(?!\d)")):
            return correction(reason)
    if not proofs or result.get("scope_outcome") in {"out_of_scope", "over_scope"}:return None
    found={k:yes(p) for k,p in proofs.items()}
    if not any(found.values()):return None
    hits=set(result["matched_checks"])
    for key,match in found.items():
        if match:hits.add(key)
        elif key in ("formula","denominator","equation") and not re.search(DIV+"|ភាគបែង|ដក|[-−]|ក្នុងចំណោម",text):
            hits.discard(key)
    if result["status"]=="needs_correction":return None
    checks=rubric["checks"]
    verified=[c for c in checks if c["id"] in hits]
    missing=[c for c in checks if c["id"] not in hits]
    if not verified:return None
    feedback="អ្នកបានបញ្ជាក់"+" និង".join(c["note"] for c in verified)+"។ "
    feedback+=" ".join(c["advice"] for c in missing) or "អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗហើយ។"
    return dict(result,status="coaching",matched_checks=[c["id"] for c in verified],
                evidence=[dict(kind="recognized_detail",key=c["id"],quote=answer,note=c["note"]) for c in verified],
                unconfirmed_checks=[c["id"] for c in missing],feedback=feedback)
