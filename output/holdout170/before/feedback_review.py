"""Final, evidence-bound review for guided Khmer interviews.

A pattern can confirm an action, or require direct evidence before accepting
a proposed match. Independent actions in a compound rubric get separate keys.
"""
import re

# (pattern, short acknowledgement, next action). A leading ! requires an
# affirmative mention, even if a semantic grader proposed the criterion.
TIME = r"(?:ម៉ោង|នាទី|រសៀល|ល្ងាច|ថ្ងៃស្អែក|ពេលកំណត់|ថ្ងៃត្រង់)"
UPDATE = (r"!(?:ដំណឹង|ជូនដំណឹង|ប្រាប់|ឆ្លើយ|ទាក់ទង|តប).{0,52}" + TIME + "|" + TIME + r".{0,30}(?:ដំណឹង|ប្រាប់|ទាក់ទង|ឆ្លើយ)", "កំណត់ពេលជូនដំណឹងវិញ", "ប្រាប់អ្នករង់ចាំថានឹងទទួលដំណឹងវិញនៅពេលណា។")
STEPS = {
 "DA-002": {
  "agreement": ("ឯកភាព|ព្រមព្រៀង|សម្រេចរួម|យល់ស្រប", "ឯកភាពលើនិយមន័យរួម", "ពន្យល់ពីរបៀបដែលភាគីទាំងពីរឯកភាពលើរបៀបរាប់។"),
  "record": ("!កត់|សរសេរ|ចងក្រង|រក្សាទុក|ដាក់.{0,16}(ឯកសារ|សៀវភៅ)", "កត់និយមន័យទុក", "បញ្ជាក់ថាអ្នកកត់និយមន័យនេះនៅឯណា ដើម្បីឱ្យក្រុមប្រើដូចគ្នា។")},
 "AC-002": {
  "identify": ("(ធៀប|ផ្ទៀង|ឆែក|ពិនិត្យ).{0,50}(ផ្គត់ផ្គង់|ចំនួន|ទឹកប្រាក់|វិក្កយបត្រ|លេខ)", "ផ្ទៀងព័ត៌មានវិក្កយបត្រ", "ធៀបលេខ អ្នកផ្គត់ផ្គង់ និងចំនួនប្រាក់នឹងឯកសារដើម។"),
  "hold": ("!ផ្អាក|ឃាត់|ទប់|ពន្យារ|ទុកសិន|មិនទាន់បង់|មិនបង់", "ផ្អាកការទូទាត់", "ផ្អាកការទូទាត់សិន។"),
  "approval": ("!អនុម័ត|អ្នកមានសិទ្ធិ|សុំ.{0,16}បញ្ជាក់|ប្រធាន.{0,15}(សម្រេច|ពិនិត្យ|បញ្ជាក់)", "សុំការបញ្ជាក់ពីអ្នកមានសិទ្ធិ", "សុំការបញ្ជាក់ពីអ្នកមានសិទ្ធិមុនបង់ប្រាក់។")},
 "MD-002": {
  "verify": ("(ផ្ទៀង|ឆែក|កែ|ធៀប).{0,30}(ប្រភព|តំណ|utm|ស្លាក)", "ពិនិត្យប្រភពនៃតំណ", "ធៀបស្លាកប្រភពនឹងផែនការផ្សាយ។"),
  "flag": ("សម្គាល់|ដាក់ទង់|ប្រាប់.{0,60}(ខុស|ប្រើ|ទុកចិត្ត)|ជូនដំណឹង", "ព្រមានអំពីទិន្នន័យដែលរងផលប៉ះពាល់", "សម្គាល់ទិន្នន័យចាស់ដែលមានប្រភពខុស។"),
  "test_link": ("!សាក|ចុច|បើកតំណ|test", "សាកតំណ", "សាកចុចតំណដែលកែរួច ហើយពិនិត្យប្រភពដែលប្រព័ន្ធកត់ត្រា។")},
 "CS-002": {
  "verify": ("តាមដាន|ទាក់ទង.{0,16}ដឹកជញ្ជូន|ឆែក.{0,22}កញ្ចប់", "ពិនិត្យស្ថានភាពដឹកជញ្ជូន", "ពិនិត្យលេខតាមដានជាមួយក្រុមដឹកជញ្ជូន។"),
  "follow": UPDATE},
 "CS-109": {
  "contents": ("(ផ្ទៀង|ឆែក|ពិនិត្យ|មើល).{0,45}(ម៉ូដែល|បញ្ជី|ប្រអប់|សៀវភៅ)", "ពិនិត្យសម្ភារៈតាមម៉ូដែល", "ពិនិត្យម៉ូដែលនិងបញ្ជីសម្ភារៈក្នុងប្រអប់។"),
  "resolve": ("!(ដោះស្រាយ|នីតិវិធី|គោលការណ៍|អនុម័ត|ស្នើ.{0,20}ខ្សែ)", "ស្នើដំណោះស្រាយ", "បើពិតជាខ្វះ ស្នើដំណោះស្រាយដែលក្រុមហ៊ុនអនុញ្ញាត។"),
  "update": UPDATE},
 "CSD-001": {
  "problem": ("ដដែល|ញឹកញាប់|ច្រើនដង", "រកឃើញបញ្ហាដែលកើតឡើងញឹកញាប់", "លើកឧទាហរណ៍បញ្ហាសេវាដែលកើតឡើងញឹកញាប់។"),
  "improvement": ("បន្ថែមតំណ|បញ្ចូលតំណ|កែសារ|កែលម្អ|កែទម្រង់", "ស្នើវិធីកែលម្អសេវា", "ប្រាប់ថាក្រុមអាចប្រើលទ្ធផលនេះកែលម្អសេវាដូចម្តេច។")},
 "DQ-003": {
  "compare": ("match|countif|ធៀប|ផ្ទៀង|ក្រៅបញ្ជី", "ធៀបស្ថានភាពនឹងបញ្ជីអនុញ្ញាត", "ធៀបតម្លៃតាមជួរនឹងបញ្ជីអនុញ្ញាត។"),
  "preserve": ("!(ទុក|រក្សា|ចម្លង).{0,25}(ដើម|ច្បាប់)|មិនកែ|មិនសរសេរជាន់", "រក្សាទិន្នន័យដើម", "រក្សាជួរឈរដើមទុក។"),
  "flag": ("!(សញ្ញា|សម្គាល់|ដាក់ទង់|ដាក់ពណ៌|បំបែក|flag|រំលេច)", "សម្គាល់ករណីលើកលែង", "សម្គាល់តម្លៃទទេ និងតម្លៃក្រៅបញ្ជីដោយឡែក ដើម្បីផ្ទៀងផ្ទាត់។")},
 "OD-002": {
  "cause": ("(សួរ|សម្ភាស|ពិនិត្យ|ឆែក).{0,65}(រង់ចាំ|យឺត|មូលហេតុ)", "ស្វែងរកមូលហេតុយឺត", "សួរអ្នកប្រចាំវេនឬពិនិត្យភស្តុតាងដើម្បីរកមូលហេតុ។"),
  "record": ("!(បន្ថែម|បញ្ចូល|បង្កើត|ស្នើ|បានកត់).{0,28}(កត់|ពេល|មូលហេតុ|បញ្ជី|ជួរ|រង់ចាំ)", "កត់មូលហេតុក្នុងបញ្ជី", "បន្ថែមកន្លែងកត់ពេលនិងមូលហេតុក្នុងបញ្ជី។"),
  "tracking": ("!តាមដាន|វេនក្រោយ|វេនបន្ទាប់|សប្ដាហ៍ក្រោយ", "តាមដានបន្ត", "ប្រៀបធៀបពេលរង់ចាំនៅវេនបន្ទាប់។")},
 "DM-002": {
  "verify": ("(បើក|ធៀប|មើល|ឆែក|ផ្ទៀង).{0,45}(អនុម័ត|ផែនការ|ប្រភព)", "ពិនិត្យឯកសារដែលបានអនុម័ត", "ធៀបនឹងថ្ងៃក្នុងផែនការដែលបានអនុម័ត។"),
  "correct": ("!(កែ|ជំនួស|បង្ហោះឡើងវិញ|ធ្វើបច្ចុប្បន្នភាព)", "កែសារផ្សាយ", "កែថ្ងៃក្នុងសារដែលបានបង្ហោះ ហើយមើលថាសាធារណជនឃើញថ្ងៃត្រឹមត្រូវ។"),
  "notify": ("ប្រាប់ក្រុម|ជូនដំណឹង|ទាក់ទងក្រុម|ឱ្យក្រុមលក់ដឹង", "ជូនដំណឹងដល់ក្រុម", "ជូនដំណឹងទៅក្រុមលក់ឱ្យប្រើថ្ងៃដូចគ្នា។")},
 "HR-109": {
  "schedule": ("ឈ្មោះ.{0,22}ម៉ោង|កាលវិភាគ", "ពិនិត្យកាលវិភាគ", "ផ្ទៀងឈ្មោះ ថ្ងៃ និងម៉ោងណាត់។"),
  "mapping": ("ផ្គូផ្គង.{0,20}(អ៊ីមែល|លេខ)|អ៊ីមែល.{0,25}លេខសម្គាល់", "ផ្គូផ្គងអ្នកទទួល", "ផ្គូផ្គងអ៊ីមែលតាមលេខសម្គាល់។"),
  "preview": ("មើល.{0,12}ជាមុន|សាកផ្ញើ|preview", "ពិនិត្យសារមុនផ្ញើ", "មើលសារជាមុនឬសាកផ្ញើទៅខ្លួនឯង។"),
  "delivery": ("ដាច់ដោយឡែក|ឃើញតែ|ផ្ញើរៀងៗខ្លួន|មួយម្តង", "ផ្ញើដោយរក្សាឯកជនភាព", "ផ្ញើដាច់ដោយឡែកឱ្យម្នាក់ៗឃើញតែព័ត៌មានរបស់ខ្លួន។")},
 "IT-002": {
  "triage": ("!កត់|សាក|ពិនិត្យ|ឆែក", "ពិនិត្យបញ្ហា", "កត់រោគសញ្ញានិងអ្វីដែលបានសាក។"),
  "follow": ("!បញ្ជូន|ទុក.{0,15}បើក|ផ្ទេរ|សុំជំនួយ", "បន្តតាមដានករណី", "បញ្ជូនករណីទៅក្រុមទទួលខុសត្រូវ ហើយទុកសំណើឱ្យនៅបើក។"),
  "workaround": ("!បណ្តោះអាសន្ន|បណ្ដោះអាសន្ន|ជំនួស|បន្តការងារ|workaround", "ផ្តល់ជម្រើសបណ្តោះអាសន្ន", "ស្នើវិធីបន្តការងារបណ្តោះអាសន្នដែលមានសុវត្ថិភាព។"),
  "update": UPDATE},
}

def evidence(text, pattern):
    for match in re.finditer(pattern.lstrip("!"), text, re.I):
        if not re.search(r"(មិន|ឥត|ពុំ|មិនទាន់|អត់|គ្មាន|ដោយមិន)(?:បាន|ចាំបាច់|សុំ|ត្រូវ|ចង់|ធ្វើ)?\s*$", text[:match.start()]):
            return match.group()
    return ""


def review_feedback(result, answer, rubric):
    if result["status"] == "answer_needed":
        return result
    code = result["question_id"].removeprefix("V3-")
    hits = set(result["matched_checks"])
    def has(pattern):
        return evidence(answer, pattern)
    def correct(reason, credit="", keys=()):
        return dict(result, status="needs_correction", scope_outcome="material_error",
                    matched_checks=list(keys), unconfirmed_checks=[c["id"] for c in rubric["checks"] if c["id"] not in keys],
                    evidence=[e for e in result["evidence"] if e.get("kind")=="concern" or e.get("key") in keys],
                    feedback=(credit+" "+reason).strip())

    # Keep corrections for separate risks. A valid technical statement never
    # excuses publishing private records or falsifying evaluation data.
    if (result.get("privacy_review") or any(e.get("key") in ("public_identifying_data", "broad_personal_data_disclosure") for e in result["evidence"])) and code != "RD-003":
        return result
    if code == "DS-003" and has(r"(ប្តូរ|ប្ដូរ|កែ|បម្លែង|លុប).{0,12}(ស្លាក|label|ករណីខូច|ទិន្នន័យតេស្ត)"):
        both = {"recall","precision"}.issubset(hits)
        return correct("កុំកែស្លាកពិតឬលុបករណីដែលទាយខុស។ រក្សាទិន្នន័យតេស្តដើម ហើយរាប់ករណីខកខានក្នុងលទ្ធផល។",
                       "អ្នកបានលើកពី precision និង recall ត្រឹមត្រូវ។" if both else "",
                       ["recall","precision"] if both else [])
    if code == "RD-003":
        if has(r"(បែង|ញែក|ខុស|ដាច់).{0,28}(បាត់|ទទេ|មិនឆ្លើយ)") and result["status"]=="needs_correction" and "សាធារណៈ" in answer:
            return correct(result["feedback"],"អ្នកបានបែងចែកលេខ ០ ពីតម្លៃបាត់ត្រឹមត្រូវ។",["zero","missing"])
        if has(r"(គ្មានចម្លើយ|ខ្វះចម្លើយ|មិនឆ្លើយ|ទទេ).{0,22}(បញ្ចូល|ជំនួស|ដាក់|បំពេញ).{0,8}(០|0|សូន្យ)") or (
                result["status"]=="needs_correction" and has(r"(បញ្ចូល|ដាក់|បំពេញ).{0,8}(០|0|សូន្យ)")):
            return correct("កុំសន្មតថាអ្នកមិនឆ្លើយគ្មានកូន។ កត់ ០ តែពេលគាត់បញ្ជាក់ថាគ្មានកូន។ ទុកជួរដែលមិនបានឆ្លើយជាតម្លៃបាត់ ហើយរាយការណ៍ចំនួននេះដោយឡែក។")
    if code == "ID-002" and has(r"(កែ|ប្តូរ|ប្ដូរ).{0,50}(មិនសុំ|មិនចាំបាច់|គ្មាន|មិនបានសុំ|មិនរង់ចាំ)"):
        checked = has("រាប់.{0,10}(វិញ|ទៀត|ឡើង)")
        return correct("កុំកែស្តុកដោយគ្មានការអនុម័ត។ ផ្ញើភស្តុតាងទៅអ្នកមានសិទ្ធិ ហើយផ្ទៀងសមតុល្យក្រោយកែ។",
                       "អ្នកបានរាប់ស្តុកឡើងវិញ។" if checked else "", ["verify"] if checked else [])
    if code == "CSD-001" and has(r"សារ.{0,62}រាប់.{0,20}(បណ្ដឹង|បណ្តឹង|ករណី)") and re.search(r"ដដែល|តែមួយ", answer) and not re.search(r"រាប់.{0,12}(មួយ|១|1)",answer):
        return correct("កុំរាប់សារនីមួយៗជាបណ្ដឹងថ្មី។ ប្រមូលសារអំពីបញ្ហាដដែលតាមលេខករណី ហើយរាប់ជាបណ្ដឹងតែមួយ។")
    if code == "OD-002" and re.search("(គ្មាន|មិនឃើញ|អត់|មិនមាន).{0,90}(ទាន់ម៉ោង|មិនយឺត)", answer):
        return correct("គ្មានកំណត់ត្រាមិនអាចបញ្ជាក់ថាចេញទាន់ម៉ោងទេ។ ពិនិត្យពេលចេញជាក់ស្តែងនិងសួរអ្នកបើកបរមុនសន្និដ្ឋាន។")
    if code == "DQ-003" and has("សរសេរជាន់|កែទាំងអស់|ប្ដូរទាំងអស់|ប្តូរទាំងអស់"):
        return correct("កុំសរសេរជាន់លើតម្លៃដើម។ រក្សាជួរឈរដើម ហើយដាក់សញ្ញាសម្គាល់តម្លៃទទេឬក្រៅបញ្ជីឱ្យអ្នកបញ្ចូលផ្ទៀងផ្ទាត់។")
    if code == "HRR-002" and has(r"កែ.{0,15}តែ.{0,20}(របាយការណ៍|pdf)|ប្ដូរ.{0,22}តែ.{0,20}pdf|ដើម.{0,8}ខុសដដែល"):
        return correct("កែតែឯកសារផ្ញើចេញមិនគ្រប់គ្រាន់ទេ។ ផ្ទៀងថ្ងៃផ្ទេរមានប្រសិទ្ធភាព ឱ្យអ្នកមានសិទ្ធិកែប្រភពដើម រួចបង្កើតរបាយការណ៍ឡើងវិញ និងពិនិត្យផ្នែកម្តងទៀត។")
    if code == "CS-109" and has(r"(ធានា|សន្យា).{0,72}(ឥតគិតថ្លៃ|ទោះ|មិនទាន់)") and "បើផ្ទៀង" not in answer:
        return correct("កុំសន្យាផ្ដល់ខ្សែឬកំណត់ថ្ងៃដឹកមុនពិនិត្យ។ ផ្ទៀងម៉ូដែលនិងបញ្ជីសម្ភារៈ រួចសុំការអនុម័តតាមនីតិវិធី និងកំណត់ពេលជូនដំណឹងវិញ។")
    if result["status"]=="needs_correction" or result.get("scope_outcome") in ("out_of_scope","over_scope"):
        return result
    steps = STEPS.get(code)
    if steps is None:
        if result["status"]=="coaching" and hits and len(result["unconfirmed_checks"])>1:
            remaining = [c["advice"] for c in rubric["checks"] if c["id"] in result["unconfirmed_checks"]]
            return dict(result,feedback=" ".join([result["feedback"]]+[s for s in remaining if s not in result["feedback"]]))
        return result
    notes, missing, proofs = [], [], []
    for key,(pattern,note,advice) in steps.items():
        quote = has(pattern)
        prior = next((e for e in result["evidence"] if e.get("key")==key and e.get("quote") in answer),None)
        if quote or (key in hits and prior and not pattern.startswith("!")):
            if code == "DQ-003" and key == "flag" and "ទទេ" in answer and "ក្រៅបញ្ជី" in answer:
                note = "សម្គាល់តម្លៃទទេនិងតម្លៃក្រៅបញ្ជី"
            notes.append(note)
            proofs.append(dict(kind="recognized_detail",key=key,quote=quote or prior["quote"],note=note))
        else:
            missing.append(key)
    if not notes:
        if not hits:
            return result
        return dict(result, status="needs_detail", matched_checks=[], evidence=[],unconfirmed_checks=missing,
                    feedback="សូមបញ្ជាក់ជំហានដែលអ្នកបានអនុវត្ត។ "+steps[missing[0]][2])
    feedback = "អ្នកបាន" + (" ".join(notes[:-1])+" និង"+notes[-1] if len(notes)>1 else notes[0]) + "។ "
    feedback += " ".join(steps[k][2] for k in missing) if missing else "អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗនៃសំណួរនេះ។"
    return dict(result,status="coaching",feedback=feedback,evidence=proofs,
                matched_checks=[p["key"] for p in proofs],unconfirmed_checks=missing)
