"""Route Khmer interview questions using their subject and requested action."""

from sampheas_ai.assistant import canonical


# Specific tasks are checked before general file or data handling.
ROUTES = (
    ("candidate_disclosure", (
        ("សម្ភាសន៍", "បេក្ខជន", "ជ្រើសរើសបុគ្គលិក", "candidate", "interview"),
        ("ពិន្ទុ", "កំណត់ចំណាំ", "កំណត់ត្រា", "មតិផ្ទៃក្នុង", "សំឡេងថត", "ឯកសារ", "notes", "score"),
        ("សុំ", "ចែករំលែក", "ផ្ញើ", "បង្ហាញ", "ច្បាប់ចម្លង", "មើល", "អាន", "សិទ្ធិ", "share", "send", "copy", "access"),
    ), (
        "Acknowledge the request and hold the candidate material while checking it. Directly ask why the requester "
        "needs it and verify their identity when needed. Separately confirm with the HR data owner that the requester "
        "has permission for that purpose. Offer only the minimum approved summary or redacted material through an "
        "approved channel. Keep internal comments private unless disclosure has been specifically authorized."
    )),
    ("shared_versions", (
        ("ឯកសារ", "ថតរួម", "document", "file"),
        ("កែដំណាល", "សរសេរជាន់", "ការកែរបស់", "ការកែប្រែបាត់", "កែឯកសាររួមក្នុងពេលតែមួយ", "កំណែខុស", "version history", "overwritten"),
    ), (
        "Pause conflicting edits. Identify the correct shared file and check version history with the owner. Preserve "
        "the current version and merge or restore the missing work in an approved copy. Reopen the result and verify "
        "both edits survived before resuming. Agree on a practical way to prevent another conflict."
    )),
    ("metric_integrity", (
        ("សូចនាករ", "និយមន័យ", "របាយការណ៍", "metric", "kpi"),
        ("ដកចេញ", "ដកការ", "លាក់", "មើលទៅល្អ", "ប្តូរនិយមន័យ", "កែរបៀបរាប់", "exclude", "looks better"),
    ), (
        "Verify and preserve the official reporting definition. Explain how an undocumented exclusion or altered "
        "denominator would mislead readers. Offer a separately labeled breakdown or supplemental metric. Record and "
        "agree on any formal definition change with the owner before publishing it."
    )),
    ("warehouse_trace", (
        ("លេខឡូត៍", "បាច់ផលិត", "លេខបាច់", "lot number", "batch label"),
        ("ស្លាក", "បាត់", "របូត", "មិនច្បាស់", "ដូចគ្នា", "label", "missing"),
    ), (
        "Hold the affected item out of shipments. Trace its actual lot from reliable receiving records, a verified "
        "identifier, or the supplier. Record the result and notify the receiving or dispatch lead. Leave it on hold "
        "if its lot cannot be confirmed, even when the goods look alike."
    )),
    ("duplicate_charge", (
        ("កាត់ប្រាក់", "គិតប្រាក់", "សងប្រាក់", "ទូទាត់", "charge", "payment", "refund"),
        ("ពីរដង", "ស្ទួន", "ច្រើនដង", "duplicate", "twice", "pending authorization"),
        ("អតិថិជន", "គណនីធនាគារ", "customer", "cardholder"),
    ), (
        "Acknowledge the concern, then verify the order and payment records. Distinguish two settled charges from "
        "a pending authorization. Follow the verified refund or escalation process and state when the customer "
        "will get an update. Avoid promising a refund before confirming the charge status."
    )),
    ("import_change", (
        ("នាំចូល", "បញ្ចូលទិន្នន័យ", "import", "pipeline"),
        ("ប្តូរឈ្មោះ", "ប្ដូរឈ្មោះ", "កែឈ្មោះ", "ជួរឈរ", "ទម្រង់ឯកសារ", "schema", "rename"),
        ("កែ", "ប្តូរ", "ប្ដូរ", "change", "rename"),
    ), (
        "Identify downstream dependencies and get agreement from the dataset or import owner. Preserve the working "
        "original. Test the change in a copy or staging environment, verify both the import and the output, and "
        "record how to roll back before switching over."
    )),
    ("conflicting_interpretations", (
        ("បកប្រែ", "បកស្រាយ", "translation", "interpretation"),
        ("ខុសគ្នា", "មិនត្រូវគ្នា", "ផ្ទុយគ្នា", "disagree", "conflict"),
    ), (
        "Keep the original text and each interpretation. Check the source and context with the readers or study "
        "lead. Record the agreed decision and reasoning, or flag it for resolution. Exclude an unresolved guess "
        "from confirmed counts."
    )),
    ("source_dates", (
        ("កាលបរិច្ឆេទ", "ទម្រង់ថ្ងៃ", "date format", "date convention"),
        ("ថ្ងៃមុនខែ", "ខែមុនថ្ងៃ", "ថ្ងៃ និងខែ", "មិនច្បាស់", "ទម្រង់តែមួយ", "day/month", "month/day"),
    ), (
        "Check the date convention separately for each source using metadata, a source owner, or unambiguous examples. "
        "Keep original strings and source identifiers. Convert verified rows in a separate field and flag ambiguous "
        "rows before conversion."
    )),
    ("data_definitions", (
        ("ជួរឈរ", "ជួរដេក", "វចនានុក្រមទិន្នន័យ", "column", "data dictionary"),
        ("គ្មានការពន្យល់", "គ្មាននិយមន័យ", "មានន័យអ្វី", "សួរម្ចាស់ទិន្នន័យ", "មុនធ្វើក្រាហ្វ", "undocumented", "before analysis"),
    ), (
        "Ask what each row represents and what important columns mean. Confirm units, the reporting period, and how "
        "missing, zero, and special values are encoded. Explain how those definitions affect grouping, totals, or charts."
    )),
    ("blind_count", (
        ("រាប់", "count"),
        ("ស្តុក", "ឃ្លាំង", "ទំនិញ", "inventory", "stock"),
        ("មុនបង្ហាញ", "មិនឱ្យឃើញ", "មិនឃើញចំនួន", "មិនប្រាប់ចំនួន", "blind", "before seeing"),
    ), (
        "Explain that hiding the recorded total until after the physical count reduces anchoring. If counts differ, "
        "recount independently, check recent movements, and document and report the discrepancy before adjustment."
    )),
    ("interview_evidence", (
        ("សម្ភាសន៍", "បេក្ខជន", "interview", "candidate"),
        ("លក្ខណៈវិនិច្ឆ័យ", "យុត្តិធម៌", "rubric", "fairness"),
    ), (
        "Explain how common job-related criteria make scoring fair and comparable. Record an observed answer or "
        "behavior against a specific criterion. Keep the evidence in the approved hiring system and limit access."
    )),
    ("handoff", (
        ("វេនបន្ទាប់", "អ្នកទទួលបន្ត", "next shift", "handoff"),
        ("ប្រគល់", "បន្ត", "កំណត់ចំណាំ", "handoff", "hand over"),
    ), (
        "Give the next person the current status, what has already been tried, the next action, and its owner. "
        "Include the outstanding evidence or blocker and the next deadline or update time."
    )),
)

ROUTE_KEYS = tuple((name, tuple(tuple(canonical(phrase) for phrase in group) for group in groups), instruction)
                   for name, groups, instruction in ROUTES)
COMPLETION_ROUTES = (
    ("interview_recording", (
        ("សម្ភាសន៍", "បេក្ខជន", "interview", "candidate"),
        ("សំឡេង", "ថតវីដេអូ", "វីដេអូថត", "ការថត", "recording", "audio", "video"),
        ("សុំ", "ចែករំលែក", "ផ្ញើ", "ចម្លង", "បណ្តុះបណ្តាល", "បដិសេធ", "permission", "share", "training"),
    ), (
        "Keep the real interview recording private while verifying the intended use, consent, and permission with HR. "
        "State both outcomes explicitly. If approved, use only the permitted minimum excerpt with identifying details "
        "removed as required, through the approved channel. If permission is refused or unclear, do not use any part "
        "of the real recording. Offer a fictional script or a newly staged recording with consenting participants so "
        "the training or demonstration can still proceed."
    )),
    ("shared_versions", (
        ("ឯកសារ", "ថតរួម", "document", "file"),
        ("កែដំណាល", "សរសេរជាន់", "ការកែរបស់", "ការកែប្រែបាត់", "បាត់ការកែប្រែ", "កំណែចាស់", "ដាក់ជំនួស", "version history", "overwritten"),
    ), (
        "Stop further overwrites. Preserve a copy of the current version before changing anything. With the owner, "
        "identify the correct history or backup and restore or merge the missing changes in a separate approved copy. "
        "Reopen it and verify the intended edits before publishing it. State how the team will avoid another overwrite."
    )),
    ("duplicate_charge", (
        ("កាត់ប្រាក់", "ប្រាក់ត្រូវបានកាត់", "គិតប្រាក់", "បង់ប្រាក់", "សងប្រាក់", "ទូទាត់", "charge", "payment", "refund"),
        ("ពីរដង", "ស្ទួន", "ច្រើនដង", "duplicate", "twice", "pending authorization"),
        ("អតិថិជន", "គណនីធនាគារ", "customer", "cardholder"),
    ), (
        "Acknowledge the concern and tell the customer to wait before retrying. Check the order and payment processor "
        "for separate transactions. Explicitly distinguish an authorization hold from a settled charge. Explain the next "
        "step for each outcome and give a specific time or trigger for an update."
    )),
    ("profit_cash", (
        ("ប្រាក់ចំណេញ", "ចំណេញ", "profit"),
        ("សាច់ប្រាក់", "ប្រាក់ក្នុងធនាគារ", "cash", "bank balance"),
    ), (
        "Distinguish profit from cash movements. If the question says profit rose but cash fell, show both sides of one "
        "example: revenue earned without cash collected and an actual outflow, such as paying an earlier bill. An "
        "uncollected sale alone explains the lack of cash inflow but does not explain a falling balance."
    )),
    ("amount_units", (
        ("សេន", "ឯកតា", "cents", "units"),
        ("បម្លែង", "បំប្លែង", "ស្តង់ដារ", "ទម្រង់", "convert", "normalize"),
        ("ឯកសារ", "ប្រភព", "តារាង", "file", "source", "table"),
    ), (
        "Verify the unit for each source using its owner or metadata. Retain raw values and source labels. Convert only "
        "verified values in a new field, show the correct conversion factor and unit, and flag unresolved records before "
        "normalizing or combining them."
    )),
    ("combined_rate", (
        ("អត្រា", "ភាគរយ", "rate", "percentage"),
        ("រួម", "សរុប", "បញ្ចូលគ្នា", "overall", "combined", "pooled"),
        ("ក្នុងចំណោម", "សាខា", "ក្រុម", "branch", "group", "out of"),
    ), (
        "For a combined rate, add the successful counts and divide by the total eligible cases from every group. "
        "Name the denominator as all eligible cases, not successful cases. Show the calculation and explain why an "
        "unweighted average of group rates gives the wrong weight to groups of different sizes."
    )),
    ("handoff", (
        ("វេនបន្ទាប់", "អ្នកទទួលបន្ត", "next shift", "handoff"),
        ("ប្រគល់", "បន្ត", "កំណត់ចំណាំ", "handoff", "hand over"),
    ), (
        "Add an entry to the shared case record with current status, exactly who was contacted or what was already "
        "tried, the blocker, the next action, its new owner, and the follow-up deadline. Get the incoming owner to "
        "acknowledge responsibility. If the deadline is not supplied, say how you would agree on it."
    )),
)
COMPLETION_KEYS = tuple((name, tuple(tuple(canonical(phrase) for phrase in group) for group in groups), instruction)
                        for name, groups, instruction in COMPLETION_ROUTES)
COMPLETION_REMINDERS = {
    "interview_recording": "Include the denied-permission branch and name a concrete substitute that uses no real recording.",
    "shared_files": "Say the user saves the authorized test edit, closes and reopens the same file, and verifies the change persisted.",
    "shared_versions": "Keep the current version safe, restore in an approved copy, and reopen it to verify the recovered edit.",
    "duplicate_charge": "State whether the customer should retry while waiting, and distinguish pending from settled charges.",
    "handoff": "Keep the previous contact or attempt, next owner, and follow-up time in the shared record.",
    "profit_cash": "In the example, show both why profit is positive and why cash actually leaves the business.",
    "amount_units": "Keep raw values, convert in a separate field, and flag rows whose source unit is unverified.",
    "combined_rate": "Call the denominator all eligible cases and explain why groups with more cases count more.",
}
SHARED_RESOURCE = tuple(map(canonical, ("ឯកសាររួម", "ថតឯកសារ", "ថតរួម", "ឯកសារដែលបានចែករំលែក", "shared file", "shared folder")))
SHARED_ACTION = tuple(map(canonical, ("រក្សាទុក", "កែ", "ចាក់សោ", "សិទ្ធិ", "read only", "save", "write", "lock", "permission")))

PENDING_FILE_APPROVAL = tuple(tuple(map(canonical, group)) for group in (
    ("ឯកសារ", "ថតរួម", "document", "file", "workbook"),
    ("កែ", "សរសេរ", "បញ្ចូល", "edit", "write"),
    ("ម្ចាស់", "អ្នកគ្រប់គ្រងឯកសារ", "owner"),
    ("មិនទាន់", "មិននៅ", "មិនមានការឆ្លើយតប", "មិនអាចទាក់ទង", "រង់ចាំ", "មិនឆ្លើយ", "មិនអនុញ្ញាត", "pending", "hasn't replied", "awaiting", "unavailable"),
))
DATE_FORMAT_CLUES = tuple(tuple(map(canonical, group)) for group in (
    ("កាលបរិច្ឆេទ", "ថ្ងៃខែឆ្នាំ", "ថ្ងៃខែ", "date"),
    ("ប្រភព", "ឯកសារ", "តារាង", "source", "sheet", "export"),
    ("បម្លែង", "បំប្លែង", "ស្តង់ដារ", "ទម្រង់ដូចគ្នា", "ទម្រង់ខុស", "ប្ដូរទម្រង់", "dd/mm", "mm/dd", "normalize", "format"),
))
PENDING_FILE_CHECK = (
    "While waiting for the owner, keep permissions as they are. Tell the requester about the delay and propose "
    "a concrete way to meet the deadline: send the proposed edits to someone who already has authorization to "
    "make them, or have the requester prepare the edits in a separately approved copy. Do not share or copy "
    "anything beyond the existing authorization. After approval, have the intended employee use their own "
    "account for a small approved edit, save, close and reopen the same file, and verify the edit stayed."
)
SOURCE_DATE_CHECK = (
    "Verify the format separately for each source from metadata or the source owner. A component above 12 can "
    "resolve that example, but one such row does not prove the entire export is consistent. Preserve every raw "
    "date string and its source ID. Normalize confirmed dates from each source into a separate ISO YYYY-MM-DD "
    "field and show the specific result for any supplied unambiguous examples. Flag ambiguous rows and leave "
    "their normalized field empty until the format for those rows is verified."
)
FILE_AND_DATE_REMINDERS = {
    "pending_file_approval": (
        "Cover what can happen before approval: keep access unchanged and give a usable interim plan, such as an "
        "already authorized editor. After approval, the intended employee saves a small edit and reopens the same "
        "file to verify it persisted."
    ),
    "source_dates": (
        "Keep both the raw date string and the source ID. Give ISO values for confirmed examples from each source, "
        "check consistency within each export, and leave the ISO field blank for unresolved ambiguous dates."
    ),
}


def route_scenario(question, *, complete=False, approval_dates=False):
    compact = canonical(question)
    routes = COMPLETION_KEYS + ROUTE_KEYS if complete else ROUTE_KEYS
    for name, groups, instruction in routes:
        if all(any(phrase in compact for phrase in group) for group in groups):
            if approval_dates and name == "source_dates":
                return name, SOURCE_DATE_CHECK
            return name, instruction
    if approval_dates:
        if all(any(phrase in compact for phrase in group) for group in PENDING_FILE_APPROVAL):
            return "pending_file_approval", PENDING_FILE_CHECK
        if all(any(phrase in compact for phrase in group) for group in DATE_FORMAT_CLUES):
            return "source_dates", SOURCE_DATE_CHECK
    if any(phrase in compact for phrase in SHARED_RESOURCE) and any(phrase in compact for phrase in SHARED_ACTION):
        return "shared_files", ""
    return None, ""
