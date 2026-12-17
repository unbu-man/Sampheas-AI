# Sampheas-AI · Voice interview checks

15 December 2026 · Local Khmer speech recognition and rubric-based feedback

## What worked

All 17 careers completed 30 distinct questions before a repeat. On the 34 additional synthetic replies the interviewer recognized the intended step and asked for the missing step in **28 of 34 cases (82.4%)**. These are controlled examples from one synthetic voice. Human speech, accents and room noise remain untested.

## Question selection and feedback

- The rotation tests checked eight sessions per career. The first six had four questions each and the last two had three. A new cycle began after all 30.
- All 510 full sample answers advanced without an extra question. For the 406 new prompts, omitting each of the two actions in turn produced 812 matching follow-ups. Supplying the missing action completed each case. These tests use the built-in examples and check consistency.
- A temporary Chromium profile completed 30 Junior Data Analyst prompts using typed replies in the voice interface across eight reloads. The next interview reset the history. A separate simulated microphone test preloaded 29 IDs to force one specific remaining question. It confirmed the suggested career, submitted two unedited spoken answers, and retained three turns after reload.

## Speech results

A pass requires credit for the intended action only and a follow-up asking about the other action. The score measures both together. A correct follow-up by chance earns no credit. The first two rows reuse the same 17 recordings. The different-wording set also informed a narrower accounting check. No model training took place.

| Test | Pass | Rate |
| --- | ---: | ---: |
| [Technical, first run](speech-initial.json) | 13/17 | 76.5% |
| [Same clips after rule changes](speech.json) | 17/17 | 100.0% |
| [Technical, different wording](alternate.json) | 14/17 | 82.4% |
| [Behavioral, different scenarios](behavioral.json) | 14/17 | 82.4% |

## Results by career

| Career | First run | Replay | New technical phrasing | Behavioral |
| --- | --- | --- | --- | --- |
| Junior Data Analyst | Miss | Pass | Pass | Miss |
| Customer Service | Pass | Pass | Pass | Pass |
| Accountant | Miss | Pass | Pass | Pass |
| Business Reporting Assistant | Pass | Pass | Pass | Pass |
| Marketing Data Assistant | Pass | Pass | Pass | Miss |
| Financial Reporting Assistant | Pass | Pass | Pass | Pass |
| Inventory Data Assistant | Miss | Pass | Miss | Pass |
| HR Reporting Assistant | Pass | Pass | Miss | Miss |
| Customer Service Data Assistant | Pass | Pass | Pass | Pass |
| Data Quality Assistant | Pass | Pass | Pass | Pass |
| Operations Data Assistant | Pass | Pass | Pass | Pass |
| Research Data Assistant | Pass | Pass | Pass | Pass |
| HR Assistant | Miss | Pass | Pass | Pass |
| Warehouse Assistant | Pass | Pass | Pass | Pass |
| Digital Marketing Assistant | Pass | Pass | Pass | Pass |
| IT Support Staff | Pass | Pass | Miss | Pass |
| Data Scientist | Pass | Pass | Pass | Pass |

## What the recognizer missed

All 34 alternate scripts passed when entered as text. The six failures below occurred with transcribed audio. When the transcript loses evidence, the interviewer can ask for a step the candidate already covered. Enable transcript review for important practice sessions.

### ជំនួយការទិន្នន័យស្តុក · V3-ID-380

ពេលផ្ទេរទំនិញពីឃ្លាំងមួយទៅឃ្លាំងមួយ តើអ្នកបង្ការការរាប់ស្តុកទ្វេដងយ៉ាងដូចម្តេច?

**Spoken script**  
ខ្ញុំដាក់ថាកំពុងដឹក ព្រោះខាងឃ្លាំងទីពីរមិនទាន់បានទទួល។

**Recognized**  
ខ្ញុំដាក់ថាកំពុងដុតព្រោះខាងឃ្លាំងទីពីរមិនទាន់បានទទួល

**Expected follow-up**  
តើអ្នកភ្ជាប់ប្រតិបត្តិការចេញនិងចូលដោយអ្វី?

**Actual follow-up**  
តើអ្នកភ្ជាប់ប្រតិបត្តិការចេញនិងចូលដោយអ្វី?

The question matched, but the system gave no credit for the step already covered.

### ជំនួយការរបាយការណ៍ធនធានមនុស្ស · V3-HRR-380

តើអ្នកគណនាអត្រាអវត្តមានសម្រាប់បុគ្គលិកដែលមានវេនខុសគ្នាយ៉ាងដូចម្តេច?

**Spoken script**  
ខ្ញុំយកម៉ោងអវត្តមានរបស់មនុស្សក្នុងផ្នែកនោះមកបូកគ្នា។

**Recognized**  
ខ្ញុំយកម៉ោកអវត្តមានរបស់មនុស្សក្នុងផ្នែកនោះមកបូកគ្នា

**Expected follow-up**  
តើអ្នកប្រើភាគបែងអ្វីសម្រាប់វេនខ្លីនិងវេនវែង?

**Actual follow-up**  
តើអ្នករាប់ពេលណាជាអវត្តមាន?

The system missed the completed step and asked for it again.

### បុគ្គលិកជំនួយបច្ចេកទេស · V3-IT-380

ម៉ាស៊ីនបោះពុម្ពមិនចេញក្រដាស តែប្រព័ន្ធបង្ហាញថាផ្ញើរួច។ តើអ្នកពិនិត្យអ្វីខ្លះ?

**Spoken script**  
ខ្ញុំពិនិត្យជួររង់ចាំ និងមើលថារើសម៉ាស៊ីនត្រូវឬទេ។

**Recognized**  
ខ្ញុំពិនិត្យជួលរង់ចាំនិងមើលថារើម៉ាស៊ីនត្រូវឬទេ

**Expected follow-up**  
តើអ្នកសាកអ្វីដើម្បីបញ្ជាក់ថាម៉ាស៊ីនដំណើរការវិញ?

**Actual follow-up**  
តើអ្នកដឹងថាឯកសារត្រូវបានផ្ញើទៅម៉ាស៊ីនត្រឹមត្រូវដោយរបៀបណា?

The system missed the completed step and asked for it again.

### អ្នកវិភាគទិន្នន័យកម្រិតដំបូង · V3-DA-329

សូមរៀបរាប់ពីរបៀបដែលអ្នកដោះស្រាយបើរកឃើញថាការបញ្ជាទិញត្រូវបានរាប់ពីរដង។ តើអ្នកប្រាប់ក្រុមដូចម្តេច?

**Spoken script**  
ខ្ញុំយកតួលេខក្នុងក្រាហ្វទៅធៀបជាមួយវិក្កយបត្រម្តងទៀតសិន។

**Recognized**  
ខ្ញុំយកតួលេខក្នុងក្រាបទៅធីបជាមួយវិកាយយាបាល់ប្រសម្តងទៀតសិន

**Expected follow-up**  
តើអ្នកនឹងរាយការណ៍អ្វីទៅក្រុម?

**Actual follow-up**  
តើអ្នកបញ្ជាក់ថាពិតជាមានកំហុសដោយវិធីណា?

The system missed the completed step and asked for it again.

### ជំនួយការទិន្នន័យទីផ្សារ · V3-MD-331

ពេលពិភាក្សាអំពីប្រភពនៃការចុះឈ្មោះ មិត្តរួមការងារមិនយល់ស្របនឹងអ្នក។ តើអ្នកធ្វើដូចម្តេចឱ្យកិច្ចប្រជុំមានលទ្ធផល?

**Spoken script**  
ខ្ញុំស្តាប់មើលសិនថាហេតុអ្វីគាត់គិតបែបហ្នឹង។

**Recognized**  
ខ្ញុំស្តាំមើលសិនថាហេតុអ្វីគាត់គិតបែបប្រាហ្នឹង

**Expected follow-up**  
តើអ្នកប្រើអ្វីដើម្បីឈានដល់ការសម្រេចរួម?

**Actual follow-up**  
តើអ្នកធ្វើអ្វីដើម្បីយល់ទស្សនៈរបស់គាត់?

The system missed the completed step and asked for it again.

### ជំនួយការរបាយការណ៍ធនធានមនុស្ស · V3-HRR-336

បើប្រធានធនធានមនុស្សប្រាប់ថារបាយការណ៍វត្តមានពិបាកប្រើ តើអ្នកទទួលមតិនោះហើយកែការងារយ៉ាងដូចម្តេច?

**Spoken script**  
ខ្ញុំកែតារាងឱ្យខ្លីជាងមុន រួចឱ្យគាត់សាកប្រើមើលម្ដងទៀត។

**Recognized**  
ខ្ញុំកែតារាងឱ្យក្លាយជាងមុនព្រួយឱ្យគាត់សារប្រើមើលម្តងទៀត

**Expected follow-up**  
តើអ្នកសួរអ្វីដើម្បីយល់បញ្ហារបស់អ្នកប្រើ?

**Actual follow-up**  
តើអ្នកសួរអ្វីដើម្បីយល់បញ្ហារបស់អ្នកប្រើ?

The question matched, but the system gave no credit for the step already covered.

## Browser example · Junior Data Analyst

ពេលភ្ជាប់តារាងការលក់នឹងតារាងទូទាត់ ចំណូលសរុបកើនទ្វេដង។ តើអ្នកសង្ស័យអ្វី?

**Recognized answer**  
ខ្ញុំពិនិត្យថាការលក់មួយមានការទូទាត់ច្រើនដូងឬអកាស

**Feedback**  
អ្នកបានលើកឡើងថា «ខ្ញុំពិនិត្យថាការលក់មួយមានការទូទាត់ច្រើនដូងឬអកាស»។

តើអ្នករៀបចំតារាងទូទាត់យ៉ាងដូចម្តេចមុនភ្ជាប់?

**Recognized answer**  
ខ្ញុំសរុបប្រាក់ទូទាត់តាមលាយបញ្ជាទិញមុនភ្ជាប់រួយធៀបចំណូលដើម

**Feedback**  
អ្នកបានលើកឡើងថា «ខ្ញុំសរុបប្រាក់ទូទាត់តាមលាយបញ្ជាទិញមុនភ្ជាប់រួយធៀបចំណូលដើម»។ អ្នកបានពន្យល់ចំណុចសំខាន់ទាំងពីរច្បាស់ហើយ។

[Browser history and full turns](browser.json) · [Question bank](Sampheas-510-Questions.md) · [Rotation and follow-up tests](../../tests/test_voice_rotation.py)
