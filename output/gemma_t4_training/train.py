DATASET_SHA256 = {'train': '90b6f8cbb19f1d770f9a829be5c491787b9db91d899a7bb2c8f1dc54e26a9510', 'validation': '0029c2f904bf84a6c37573645e147df5fcc01f5d87c0cc78ba889f17a83757c3', 'test': 'a3feab7171305280b25511cc30c3ebf5079742cb323570f23b0c91a1223bd533'}
DATA = {'train': [{'id': 'V3-DA-002-F1', 'family': 'analyst_ambiguous_metric', 'role': 'អ្នកវិភាគទិន្នន័យកម្រិតដំបូង', 'question': 'សូមលើកឧទាហរណ៍ពីពេលដែលមនុស្សពីរនាក់ឱ្យនិយមន័យខុសគ្នាចំពោះតួលេខតែមួយ។ តើអ្នកដោះស្រាយដូចម្តេច?', 'candidate': 'មិត្តរួមក្រុមខ្ញុំរាប់ការបញ្ជាទិញដែលបានលុប ខុសពីខ្ញុំ។', 'feedback': '«មិត្តរួមក្រុមខ្ញុំរាប់ការបញ្ជាទិញដែលបានលុប ខុសពីខ្ញុំ។» ភាពខុសគ្នាដែលអ្នកលើកមានចំណុចច្បាស់។ ប្រាប់បន្ថែមថាអ្នកយកអ្វីទៅសម្របសម្រួល ក្រុមជ្រើសនិយមន័យណា ហើយអ្នកកត់វានៅឯណា។', 'source': 'curated v3'}, {'id': 'V3-BR-002-F1', 'family': 'reporting_late_branch', 'role': 'ជំនួយការរបាយការណ៍អាជីវកម្ម', 'question': 'តើអ្នកធ្លាប់ធ្វើរបាយការណ៍ប្រចាំសប្តាហ៍ពេលសាខាមួយផ្ញើតួលេខយឺតដែរឬទេ?', 'candidate': 'ខ្ញុំបានផ្ញើរបាយការណ៍បឋម ហើយសម្គាល់សាខាដែលមិនទាន់ផ្ញើទិន្នន័យ។', 'feedback': '«ខ្ញុំបានផ្ញើរបាយការណ៍បឋម ហើយសម្គាល់សាខាដែលមិនទាន់ផ្ញើទិន្នន័យ។» អ្នកបានបង្ហាញស្ថានភាពទិន្នន័យឱ្យអ្នកអានដឹង។ បន្ថែមពីរបៀបដែលអ្នកតាមយកទិន្នន័យ និងជូនដំណឹងពេលចេញកំណែពេញលេញ។', 'source': 'curated v3'}, {'id': 'V3-MD-002-F1', 'family': 'marketing_data_tracking_error', 'role': 'ជំនួយការទិន្នន័យទីផ្សារ', 'question': 'សូមរៀបរាប់ពីពេលដែលអ្នករកឃើញថាតំណយុទ្ធនាការមួយដាក់ឈ្មោះប្រភពខុស។', 'candidate': 'ខ្ញុំបានសាកតំណ ហើយជូនដំណឹងអ្នកផ្ញើឱ្យកែប្រភព។', 'feedback': '«ខ្ញុំបានសាកតំណ ហើយជូនដំណឹងអ្នកផ្ញើឱ្យកែប្រភព។» អ្នកបានផ្ទៀងផ្ទាត់បញ្ហា និងទាក់ទងអ្នកដែលអាចកែបាន។ បន្ថែមថាអ្នកធ្វើដូចម្តេចជាមួយទិន្នន័យដែលកត់ច្រឡំរួចហើយ។', 'source': 'curated v3'}, {'id': 'V3-FR-002-F1', 'family': 'finance_reporting_variance_followup', 'role': 'ជំនួយការរបាយការណ៍ហិរញ្ញវត្ថុ', 'question': 'សូមលើកឧទាហរណ៍ពីពេលដែលអ្នកត្រូវពន្យល់ពីចំណាយលើសថវិកា។', 'candidate': 'ខ្ញុំបានពិនិត្យបង្កាន់ដៃ រួចឃើញថាមានការធ្វើដំណើរបន្ថែម។', 'feedback': '«ខ្ញុំបានពិនិត្យបង្កាន់ដៃ រួចឃើញថាមានការធ្វើដំណើរបន្ថែម។» អ្នកបានបញ្ជាក់ប្រភព និងមូលហេតុ។ ពន្យល់ថាអ្នកបង្ហាញលទ្ធផលឱ្យក្រុមយល់ដោយរបៀបណា និងក្រុមយកវាទៅប្រើអ្វី។', 'source': 'curated v3'}, {'id': 'V3-ID-002-F1', 'family': 'inventory_count_mismatch_followup', 'role': 'ជំនួយការទិន្នន័យស្តុក', 'question': 'សូមរៀបរាប់ពីពេលមួយដែលចំនួនរាប់ពិតខុសពីចំនួនក្នុងប្រព័ន្ធស្តុក។', 'candidate': 'ខ្ញុំសុំមិត្តរួមក្រុមរាប់ម្ដងទៀតពេលឃើញចំនួនខុស។', 'feedback': '«ខ្ញុំសុំមិត្តរួមក្រុមរាប់ម្ដងទៀតពេលឃើញចំនួនខុស។» ការរាប់ជាថ្មីជួយបំបែកកំហុសរាប់ចេញពីកំហុសកត់ត្រា។ បន្ថែមថាអ្នកផ្ទៀងផ្ទាត់ប័ណ្ណចូលឬចេញណា និងថាលទ្ធផលចុងក្រោយយ៉ាងដូចម្តេច។', 'source': 'curated v3'}, {'id': 'V3-HRR-002-F1', 'family': 'hr_reporting_wrong_department', 'role': 'ជំនួយការរបាយការណ៍ធនធានមនុស្ស', 'question': 'សូមរៀបរាប់ពីករណីដែលបុគ្គលិកម្នាក់បង្ហាញក្នុងផ្នែកខុសលើរបាយការណ៍។', 'candidate': 'ខ្ញុំសួរអ្នកកាន់ឯកសារពីថ្ងៃផ្ទេរផ្នែក។', 'feedback': '«ខ្ញុំសួរអ្នកកាន់ឯកសារពីថ្ងៃផ្ទេរផ្នែក។» អ្នកបានផ្ទៀងផ្ទាត់កាលបរិច្ឆេទជាមួយប្រភពត្រឹមត្រូវ។ បន្តថាអ្នកប្រើថ្ងៃនោះសម្រេចការរាប់យ៉ាងដូចម្តេច និងជូនដំណឹងអ្នកទទួលដោយរបៀបណា។', 'source': 'curated v3'}, {'id': 'V3-CSD-002-F1', 'family': 'service_data_label_alignment', 'role': 'ជំនួយការទិន្នន័យសេវាអតិថិជន', 'question': 'តើអ្នកធ្លាប់ជួយក្រុមដោះស្រាយករណីដែលមនុស្សម្នាក់ៗដាក់ប្រភេទបណ្ដឹងមិនដូចគ្នាដែរឬទេ?', 'candidate': 'យើងយកបណ្ដឹងប្រាំមកសាកដាក់ប្រភេទដោយឡែកពីគ្នា។', 'feedback': '«យើងយកបណ្ដឹងប្រាំមកសាកដាក់ប្រភេទដោយឡែកពីគ្នា។» វិធីសាកនេះជួយបង្ហាញចំណុចដែលក្រុមយល់ខុសគ្នា។ ប្រាប់ថាអ្នកកំណត់ប្រភេទឡើងវិញយ៉ាងដូចម្តេច និងផ្ទៀងផ្ទាត់ថាក្រុមប្រើបានដូចគ្នា។', 'source': 'curated v3'}, {'id': 'V3-DQ-002-F1', 'family': 'quality_block_release', 'role': 'ជំនួយការគុណភាពទិន្នន័យ', 'question': 'តើអ្នកបានប្រាប់ក្រុមយ៉ាងដូចម្តេចពេលរកឃើញបញ្ហាទិន្នន័យមុនពេលចេញផ្សាយរបាយការណ៍?', 'candidate': 'ខ្ញុំប្រាប់ក្រុមថាជួរខ្លះអត់មានលេខសម្គាល់។', 'feedback': '«ខ្ញុំប្រាប់ក្រុមថាជួរខ្លះអត់មានលេខសម្គាល់។» អ្នកបានកំណត់បញ្ហាច្បាស់។ បន្ថែមចំនួនជួរដែលរងផលប៉ះពាល់ និងណែនាំថាផ្នែកណាគួរផ្អាករហូតដល់ពិនិត្យឡើងវិញ។', 'source': 'curated v3'}, {'id': 'V3-OD-002-F1', 'family': 'operations_data_unlogged_delay', 'role': 'ជំនួយការទិន្នន័យប្រតិបត្តិការ', 'question': 'តើអ្នកធ្លាប់រកឃើញមូលហេតុនៃការយឺតដែលបញ្ជីប្រតិបត្តិការមិនបានកត់ដែរឬទេ?', 'candidate': 'ខ្ញុំសួរអ្នកចាត់ចែងវេន ហើយដឹងថាគេរង់ចាំទ្វារផ្ទុក។', 'feedback': '«ខ្ញុំសួរអ្នកចាត់ចែងវេន ហើយដឹងថាគេរង់ចាំទ្វារផ្ទុក។» អ្នកបានរកប្រភពពិត និងមូលហេតុ។ បន្ថែមវិធីកត់មូលហេតុនេះនៅពេលក្រោយ ដើម្បីវាស់ថាវាកើតញឹកញាប់ប៉ុន្មាន។', 'source': 'curated v3'}, {'id': 'V3-RD-002-F1', 'family': 'research_ambiguous_survey_choice', 'role': 'ជំនួយការទិន្នន័យស្រាវជ្រាវ', 'question': 'តើអ្នកធ្លាប់ដោះស្រាយចម្លើយស្ទង់មតិដែលមិនចូលក្នុងជម្រើសណាមួយដែរឬទេ?', 'candidate': 'ខ្ញុំនឹងរក្សាចម្លើយដើម និងសម្គាល់ករណីដែលមិនច្បាស់។', 'feedback': '«ខ្ញុំនឹងរក្សាចម្លើយដើម និងសម្គាល់ករណីដែលមិនច្បាស់។» អ្នកបានរក្សាភស្តុតាង និងកំណត់ករណីត្រូវពិនិត្យ។ បន្ថែមអ្នកដែលអ្នកសុំពិគ្រោះ និងរបៀបសរសេរច្បាប់កូដឱ្យក្រុមអនុវត្តដូចគ្នា។', 'source': 'curated v3'}, {'id': 'V3-AC-002-F1', 'family': 'accounting_duplicate_bill_control', 'role': 'គណនេយ្យករ', 'question': 'សូមលើកករណីមួយដែលអ្នកសង្ស័យថាវិក្កយបត្រអ្នកផ្គត់ផ្គង់មួយត្រូវបានបញ្ចូលពីរដង។', 'candidate': 'ខ្ញុំបានប្រៀបធៀបលេខវិក្កយបត្រ និងទឹកប្រាក់។', 'feedback': '«ខ្ញុំបានប្រៀបធៀបលេខវិក្កយបត្រ និងទឹកប្រាក់។» អ្នកបានជ្រើសចំណុចសំខាន់សម្រាប់សម្គាល់វិក្កយបត្រស្ទួន។ បន្ថែមការផ្ទៀងផ្ទាត់អ្នកផ្គត់ផ្គង់ និងវិធីផ្អាកការទូទាត់រហូតដល់បញ្ជាក់ច្បាស់។', 'source': 'curated v3'}, {'id': 'V3-CS-002-F1', 'family': 'service_delivery_delay', 'role': 'បុគ្គលិកសេវាអតិថិជន', 'question': 'សូមរៀបរាប់ពីពេលដែលអ្នកជួយអតិថិជនដែលមិនបានទទួលកញ្ចប់នៅថ្ងៃដែលបានសន្យា។', 'candidate': 'ខ្ញុំសុំលេខតាមដាន ហើយសួរក្រុមដឹកជញ្ជូនពីស្ថានភាព។', 'feedback': '«ខ្ញុំសុំលេខតាមដាន ហើយសួរក្រុមដឹកជញ្ជូនពីស្ថានភាព។» អ្នកបានចាប់ផ្ដើមផ្ទៀងផ្ទាត់ជាមួយក្រុមពាក់ព័ន្ធ។ ប្រាប់របៀបដែលអ្នកទទួលស្គាល់ផលប៉ះពាល់ និងពេលដែលអ្នកជូនដំណឹងអតិថិជនវិញ។', 'source': 'curated v3'}, {'id': 'V3-HR-002-F1', 'family': 'hr_assistant_interview_reschedule', 'role': 'ជំនួយការធនធានមនុស្ស', 'question': 'សូមប្រាប់ពីរបៀបដែលអ្នកដោះស្រាយពេលអ្នកសម្ភាសត្រូវប្តូរពេលភ្លាមៗ។', 'candidate': 'ខ្ញុំបានទាក់ទងបេក្ខជន ហើយផ្ដល់ពេលជំនួសពីរ។', 'feedback': '«ខ្ញុំបានទាក់ទងបេក្ខជន ហើយផ្ដល់ពេលជំនួសពីរ។» អ្នកបានជូនជម្រើសឱ្យបេក្ខជន។ បន្ថែមថាអ្នកបញ្ជាក់ពេលថ្មី និងធ្វើបច្ចុប្បន្នភាពប្រតិទិនឱ្យអ្នកពាក់ព័ន្ធទាំងអស់យ៉ាងដូចម្តេច។', 'source': 'curated v3'}, {'id': 'V3-WH-002-F1', 'family': 'warehouse_torn_package', 'role': 'បុគ្គលិកឃ្លាំង', 'question': 'សូមលើកករណីដែលអ្នកឃើញកេសខូចពេលទទួលទំនិញ។', 'candidate': 'ខ្ញុំដាក់កេសខូចដាច់ដោយឡែក និងថតរូប។', 'feedback': '«ខ្ញុំដាក់កេសខូចដាច់ដោយឡែក និងថតរូប។» អ្នកបានការពារកុំឱ្យកេសខូចចូលស្តុកលក់ និងរក្សាភស្តុតាង។ បន្ថែមកន្លែងដែលអ្នកកត់បញ្ហា និងអ្នកដែលអ្នកជូនដំណឹង។', 'source': 'curated v3'}, {'id': 'V3-DM-002-F1', 'family': 'digital_wrong_promotion_date', 'role': 'ជំនួយការទីផ្សារឌីជីថល', 'question': 'សូមប្រាប់ពីពេលដែលអ្នកឃើញថ្ងៃបញ្ចប់ប្រូម៉ូសិនខុសនៅក្នុងសារដែលបានបង្ហោះ។', 'candidate': 'ខ្ញុំនឹងផ្ទៀងផ្ទាត់ថ្ងៃត្រឹមត្រូវ ហើយកែសារដែលបានបង្ហោះ។', 'feedback': '«ខ្ញុំនឹងផ្ទៀងផ្ទាត់ថ្ងៃត្រឹមត្រូវ ហើយកែសារដែលបានបង្ហោះ។» អ្នកបានគ្របដណ្ដប់ការពិនិត្យ និងការកែ។ បន្ថែមការជូនដំណឹងក្រុមឆ្លើយអតិថិជន និងជំហានបង្ការកំហុសដដែល។', 'source': 'curated v3'}, {'id': 'V3-IT-002-F1', 'family': 'it_support_no_quick_fix', 'role': 'បុគ្គលិកជំនួយបច្ចេកទេស', 'question': 'សូមរៀបរាប់ពីពេលដែលអ្នកមិនអាចដោះស្រាយបញ្ហាបច្ចេកទេសឱ្យអ្នកប្រើភ្លាមៗ។', 'candidate': 'ខ្ញុំស្នើឱ្យគាត់ប្រើម៉ាស៊ីនបោះពុម្ពផ្សេងជាបណ្ដោះអាសន្ន។', 'feedback': '«ខ្ញុំស្នើឱ្យគាត់ប្រើម៉ាស៊ីនបោះពុម្ពផ្សេងជាបណ្ដោះអាសន្ន។» អ្នកបានជួយឱ្យការងាររបស់គាត់បន្ត។ បន្ថែមការកត់ព័ត៌មានបញ្ហាសម្រាប់ក្រុមជំនាញ និងពេលដែលអ្នកជូនព័ត៌មានវិញ។', 'source': 'curated v3'}, {'id': 'V3-DS-002-F1', 'family': 'science_baseline_beats_model', 'role': 'អ្នកវិទ្យាសាស្ត្រទិន្នន័យ', 'question': 'សូមលើកករណីដែលវិធីសាមញ្ញធ្វើបានល្អជាងម៉ូដែលដែលអ្នកបានសាក។', 'candidate': 'ម៉ូដែលខ្ញុំខុសច្រើនជាងការប្រើតួលេខសប្តាហ៍មុន។', 'feedback': '«ម៉ូដែលខ្ញុំខុសច្រើនជាងការប្រើតួលេខសប្តាហ៍មុន។» អ្នកបានផ្ដល់លទ្ធផលប្រៀបធៀបច្បាស់។ បន្ថែមថាអ្នកវាស់កំហុសលើទិន្នន័យដូចគ្នាឬអត់ និងក្រុមសម្រេចប្រើវិធីណា។', 'source': 'curated v3'}, {'id': 'V3-ALL-002-F1', 'family': 'all_role_deadline_conflict', 'role': 'គ្រប់មុខតំណែង', 'question': 'សូមលើកឧទាហរណ៍ពីពេលដែលអ្នកទទួលកិច្ចការបន្ទាន់ពីរដែលមានថ្ងៃកំណត់ដូចគ្នា។', 'candidate': 'ខ្ញុំសួរអ្នកគ្រប់គ្រងថាកិច្ចការណាត្រូវធ្វើមុន។', 'feedback': '«ខ្ញុំសួរអ្នកគ្រប់គ្រងថាកិច្ចការណាត្រូវធ្វើមុន។» អ្នកបានសម្របអាទិភាពជាមួយអ្នកគ្រប់គ្រង។ ប្រាប់ថាអ្នកប្រើលក្ខខណ្ឌអ្វីដើម្បីសម្រេច និងជូនដំណឹងអ្នករងផលប៉ះពាល់យ៉ាងដូចម្តេច។', 'source': 'curated v3'}, {'family': 'reporting_late_branch', 'role': 'ជំនួយការរបាយការណ៍អាជីវកម្ម', 'question': 'តើអ្នកធ្លាប់ធ្វើរបាយការណ៍ប្រចាំសប្តាហ៍ពេលសាខាមួយផ្ញើតួលេខយឺតដែរឬទេ?', 'id': 'V3-BR-002-FULL', 'candidate': 'សាខាមួយមិនទាន់ផ្ញើតួលេខដល់ម៉ោងបិទរបាយការណ៍។ ខ្ញុំទាក់ទងអ្នកទទួលខុសត្រូវ ហើយផ្ញើរបាយការណ៍បឋមដែលសម្គាល់ថាខ្វះសាខានោះ។ ពេលទិន្នន័យមកដល់ ខ្ញុំធ្វើបច្ចុប្បន្នភាព និងជូនដំណឹងអ្នកដែលបានទទួលកំណែបឋម។', 'feedback': 'អ្នកបានសម្គាល់របាយការណ៍បឋមថាខ្វះសាខាមួយ ហើយជូនដំណឹងអ្នកទទួលម្តងទៀតពេលមានទិន្នន័យពេញ។ ចម្លើយនេះគ្រប់គ្រាន់ ព្រោះអ្នកបានបញ្ជាក់ការតាមដាន និងការធ្វើបច្ចុប្បន្នភាព។', 'source': 'complete training-family response'}, {'family': 'reporting_late_branch', 'role': 'ជំនួយការរបាយការណ៍អាជីវកម្ម', 'question': 'តើអ្នកធ្លាប់ធ្វើរបាយការណ៍ប្រចាំសប្តាហ៍ពេលសាខាមួយផ្ញើតួលេខយឺតដែរឬទេ?', 'id': 'V3-BR-002-CORRECT', 'candidate': 'ខ្ញុំបានសម្គាល់ឈ្មោះសាខាដែលយឺត ហើយបញ្ចូលចំណូលរបស់សាខានោះជា ០ ដើម្បីចេញសរុប។', 'feedback': 'អ្នកបានសម្គាល់សាខាដែលយឺតរួច។ ចំណុចត្រូវកែគឺការដាក់ចំណូលដែលមិនទាន់ដឹងជា ០។ សូមទុកវាឱ្យនៅទទេ ដាក់ស្លាករបាយការណ៍ថាបណ្ដោះអាសន្ន ហើយធ្វើបច្ចុប្បន្នភាពពេលផ្ទៀងផ្ទាត់តួលេខបាន។', 'source': 'correction training-family response'}, {'family': 'accounting_duplicate_bill_control', 'role': 'គណនេយ្យករ', 'question': 'សូមលើកករណីមួយដែលអ្នកសង្ស័យថាវិក្កយបត្រអ្នកផ្គត់ផ្គង់មួយត្រូវបានបញ្ចូលពីរដង។', 'id': 'V3-AC-002-CORRECT', 'candidate': 'ខ្ញុំឃើញលេខវិក្កយបត្រដូចគ្នា ប៉ុន្តែខ្ញុំនឹងទូទាត់ទាំងពីរសិន ដើម្បីកុំឱ្យយឺត។', 'feedback': 'អ្នកបានសង្កេតថាលេខវិក្កយបត្រដូចគ្នា។ ជំហានដែលត្រូវកែគឺការទូទាត់ទាំងពីរមុនផ្ទៀងផ្ទាត់។ សូមផ្អាកជួរដែលសង្ស័យ ហើយពិនិត្យវិក្កយបត្រដើមជាមួយអ្នកអនុម័ត មុនសម្រេចទូទាត់។', 'source': 'correction training-family response'}, {'family': 'service_delivery_delay', 'role': 'បុគ្គលិកសេវាអតិថិជន', 'question': 'សូមរៀបរាប់ពីពេលដែលអ្នកជួយអតិថិជនដែលមិនបានទទួលកញ្ចប់នៅថ្ងៃដែលបានសន្យា។', 'id': 'V3-CS-002-FULL', 'candidate': 'ខ្ញុំស្តាប់ហើយទទួលស្គាល់ថាអតិថិជនបានរង់ចាំយូរ។ ខ្ញុំផ្ទៀងផ្ទាត់លេខតាមដាន និងសួរក្រុមដឹកជញ្ជូនពីកាលវិភាគថ្មី។ ខ្ញុំជូនដំណឹងវិញតាមពេលដែលបានសន្យា ហើយអតិថិជនបានជ្រើសយកពេលទទួលថ្មី។', 'feedback': 'អ្នកបានស្តាប់ការព្រួយបារម្ភ ផ្ទៀងផ្ទាត់លេខតាមដាន និងជូនដំណឹងតាមពេលសន្យា។ អ្នកក៏បានប្រាប់លទ្ធផលថាអតិថិជនជ្រើសពេលទទួលថ្មី ដូច្នេះចម្លើយនេះពេញលេញ។', 'source': 'complete training-family response'}, {'family': 'hr_assistant_interview_reschedule', 'role': 'ជំនួយការធនធានមនុស្ស', 'question': 'សូមប្រាប់ពីរបៀបដែលអ្នកដោះស្រាយពេលអ្នកសម្ភាសត្រូវប្តូរពេលភ្លាមៗ។', 'id': 'V3-HR-002-FULL', 'candidate': 'ខ្ញុំសួរអ្នកសម្ភាសពីពេលទំនេរថ្មី ហើយផ្ដល់ជម្រើសពីរទៅបេក្ខជនដោយជូនដំណឹងឱ្យបានឆាប់។ ក្រោយបេក្ខជនបញ្ជាក់ ខ្ញុំកែប្រតិទិន និងផ្ញើព័ត៌មានថ្មីឱ្យអ្នកចូលរួមទាំងអស់។ វាជួយកុំឱ្យនរណាម្នាក់ទៅតាមពេលចាស់។', 'feedback': 'អ្នកបានផ្ដល់ជម្រើសពីរ ទទួលការបញ្ជាក់ពីបេក្ខជន និងកែប្រតិទិនឱ្យអ្នកចូលរួមទាំងអស់។ នេះជាចម្លើយពេញលេញដែលបង្ហាញទាំងវិធីសម្របសម្រួល និងរបៀបជៀសវាងការច្រឡំពេល។', 'source': 'complete training-family response'}, {'family': 'warehouse_torn_package', 'role': 'បុគ្គលិកឃ្លាំង', 'question': 'សូមលើកករណីដែលអ្នកឃើញកេសខូចពេលទទួលទំនិញ។', 'id': 'V3-WH-002-FULL', 'candidate': 'ខ្ញុំរកឃើញកេសសើមពេលចុះទំនិញ។ ខ្ញុំដាក់កេសនោះដាច់ដោយឡែក ថតស្ថានភាព និងកត់លើប័ណ្ណទទួល។ ខ្ញុំជូនដំណឹងអ្នកទទួលខុសត្រូវឱ្យពិនិត្យមុនដាក់លក់ ហើយកេសដែលនៅល្អត្រូវបានទទួលតាមធម្មតា។', 'feedback': 'អ្នកបានដាក់កេសសើមដាច់ដោយឡែក ថតស្ថានភាព កត់លើប័ណ្ណ និងជូនដំណឹងអ្នកទទួលខុសត្រូវ។ ជំហានទាំងនេះគ្របដណ្តប់ការការពារទំនិញ និងការផ្ទៀងផ្ទាត់មុនដាក់លក់។', 'source': 'complete training-family response'}, {'family': 'digital_wrong_promotion_date', 'role': 'ជំនួយការទីផ្សារឌីជីថល', 'question': 'សូមប្រាប់ពីពេលដែលអ្នកឃើញថ្ងៃបញ្ចប់ប្រូម៉ូសិនខុសនៅក្នុងសារដែលបានបង្ហោះ។', 'id': 'V3-DM-002-FULL', 'candidate': 'ខ្ញុំផ្ទៀងផ្ទាត់ថ្ងៃជាមួយផែនការដែលបានអនុម័ត ហើយជូនដំណឹងអ្នកគ្រប់គ្រង។ ខ្ញុំកែសារនៅឆានែលដែលបានបង្ហោះ និងបញ្ជូនថ្ងៃត្រឹមត្រូវទៅក្រុមឆ្លើយអតិថិជន។ បន្ទាប់មកខ្ញុំបន្ថែមការផ្ទៀងផ្ទាត់ថ្ងៃក្នុងបញ្ជីមុនបង្ហោះ។', 'feedback': 'អ្នកបានផ្ទៀងផ្ទាត់ថ្ងៃ កែសារដែលបានបង្ហោះ និងជូនដំណឹងក្រុមឆ្លើយអតិថិជន។ ការបន្ថែមជំហានពិនិត្យថ្ងៃមុនបង្ហោះក៏ឆ្លើយតបផ្នែកបង្ការកំហុសបានច្បាស់។ ចម្លើយនេះពេញលេញ។', 'source': 'complete training-family response'}, {'family': 'all_role_deadline_conflict', 'role': 'គ្រប់មុខតំណែង', 'question': 'សូមលើកឧទាហរណ៍ពីពេលដែលអ្នកទទួលកិច្ចការបន្ទាន់ពីរដែលមានថ្ងៃកំណត់ដូចគ្នា។', 'id': 'V3-ALL-002-FULL', 'candidate': 'ខ្ញុំទទួលសំណើរៀបចំឯកសារពីរដែលត្រូវប្រគល់ថ្ងៃតែមួយ។ ខ្ញុំសួរអ្នកគ្រប់គ្រងថាមួយណារារាំងការងារអ្នកដទៃបើពន្យារ ហើយព្រមព្រៀងធ្វើផ្នែកនោះមុន។ ខ្ញុំជូនពេលថ្មីឱ្យក្រុមទីពីរ ហើយប្រគល់ទាំងពីរតាមពេលដែលព្រមព្រៀង។', 'feedback': 'អ្នកបានពន្យល់លក្ខខណ្ឌកំណត់អាទិភាព គឺការងារដែលអ្នកផ្សេងរង់ចាំ។ អ្នកបានព្រមព្រៀងពេលថ្មីជាមួយក្រុមទីពីរ និងប្រាប់ថាបានប្រគល់ទាំងពីរតាមពេល។ ចម្លើយនេះមានសកម្មភាព និងលទ្ធផលច្បាស់។', 'source': 'complete training-family response'}, {'id': 'BKH-003', 'family': 'refund_expectations', 'role': 'បុគ្គលិកសេវាអតិថិជន', 'question': 'អតិថិជនម្នាក់ទូរស័ព្ទមកសុំប្រាក់វិញនៅថ្ងៃនេះ ប៉ុន្តែអ្នកមិនអាចអនុម័តការសងប្រាក់ដោយខ្លួនឯងបាន។ តើអ្នកនឹងនិយាយអ្វី និងតាមដានករណីនេះដូចម្តេច?', 'candidate': 'ខ្ញុំនឹងសុំលេខបញ្ជាទិញ ហើយពិនិត្យថាគាត់មានសិទ្ធិទទួលប្រាក់វិញឬអត់។ បើត្រូវការអនុម័ត ខ្ញុំនឹងបញ្ជូនទៅអ្នកគ្រប់គ្រង។', 'feedback': 'អ្នកបានលើកពីការពិនិត្យលេខបញ្ជាទិញ និងបញ្ជូនទៅអ្នកគ្រប់គ្រងរួចហើយ។ សូមបន្ថែមប្រយោគខ្លីមួយទទួលស្គាល់ការរង់ចាំរបស់អតិថិជន និងប្រាប់ពេលដែលអ្នកនឹងទាក់ទងគាត់វិញអំពីស្ថានភាព។ ការកំណត់ពេលជូនដំណឹងជួយឱ្យគាត់ដឹងថាត្រូវរំពឹងអ្វី។', 'source': 'behavioral Markdown'}, {'id': 'BKH-004', 'family': 'shift_handover', 'role': 'បុគ្គលិកសេវាអតិថិជន', 'question': 'ជិតចប់វេនការងារ ហើយករណីអតិថិជនមួយនៅតែរង់ចាំចម្លើយពីក្រុមជួសជុល។ តើអ្នកនឹងប្រគល់ករណីឱ្យអ្នកវេនបន្ទាប់ដូចម្តេច ដើម្បីឱ្យអតិថិជនមិនចាំបាច់ពន្យល់រឿងដដែលម្តងទៀត?', 'candidate': 'ខ្ញុំនឹងកត់បញ្ហា និងអ្វីដែលយើងបានសាកល្បងក្នុងប្រព័ន្ធ។ រួចខ្ញុំនឹងផ្ញើលេខករណីឱ្យអ្នកវេនបន្ទាប់។', 'feedback': 'អ្នកបានរក្សាទុកបញ្ហា និងជំហានដែលបានសាកល្បង ហើយបានផ្ញើលេខករណីរួច។ សូមបន្ថែមម៉ោងដែលត្រូវទាក់ទងអតិថិជនវិញ និងឱ្យអ្នកវេនបន្ទាប់បញ្ជាក់ថាគាត់ជាអ្នកតាមដានករណីនេះ។', 'source': 'behavioral Markdown'}, {'id': 'BKH-005', 'family': 'missing_receipt_at_close', 'role': 'គណនេយ្យករ', 'question': 'នៅថ្ងៃបិទបញ្ជី មិត្តរួមការងារសុំឱ្យអ្នកកត់ចំណាយមួយមុន ព្រោះគាត់រកបង្កាន់ដៃមិនទាន់ឃើញ។ តើអ្នកនឹងដោះស្រាយយ៉ាងដូចម្តេច ដើម្បីឱ្យបញ្ជីបិទបានទាន់ពេល និងនៅតែអាចផ្ទៀងផ្ទាត់បាន?', 'candidate': 'ខ្ញុំនឹងពិនិត្យគោលការណ៍ ហើយសុំការអនុម័តពីអ្នកគ្រប់គ្រង មុនកត់ចំណាយជាបណ្តោះអាសន្ន។', 'feedback': 'អ្នកបាននិយាយពីគោលការណ៍ និងការអនុម័តមុនកត់ជាបណ្តោះអាសន្នរួចហើយ។ សូមបន្ថែមថាអ្នកនឹងសុំកំណត់ត្រាទូទាត់ ឬភស្តុតាងផ្សេងទៀត ហើយកត់ថាអ្នកណាត្រូវរកបង្កាន់ដៃដើម និងត្រូវរកឱ្យបាននៅថ្ងៃណា។', 'source': 'behavioral Markdown'}, {'id': 'BKH-006', 'family': 'misplaced_stock', 'role': 'បុគ្គលិកឃ្លាំង', 'question': 'មុនរថយន្តចេញដឹក អ្នករកទំនិញមួយមិនឃើញនៅធ្នើដែលប្រព័ន្ធបានបង្ហាញ។ តើអ្នកនឹងស្វែងរក និងជូនដំណឹងដល់ក្រុមដឹកជញ្ជូនដូចម្តេច?', 'candidate': 'ខ្ញុំនឹងពិនិត្យលេខកូដលើបញ្ជី ហើយមើលកំណត់ត្រាផ្លាស់ទីទំនិញ។ បើរកមិនឃើញ ខ្ញុំនឹងប្រាប់អ្នកគ្រប់គ្រង។', 'feedback': 'អ្នកបានលើកពីការផ្ទៀងផ្ទាត់លេខកូដ និងប្រវត្តិផ្លាស់ទី ហើយដឹងថាត្រូវប្រាប់អ្នកគ្រប់គ្រងបើរកមិនឃើញ។ សូមបន្ថែមថាអ្នកនឹងប្រាប់ក្រុមដឹកជញ្ជូនមុនរថយន្តចេញ និងកត់ចំនួនទំនិញដែលខ្វះ ដើម្បីឱ្យក្រុមសម្រេចចិត្តបានទាន់ពេល។', 'source': 'behavioral Markdown'}, {'id': 'BKH-007', 'family': 'mistaken_recipient', 'role': 'ជំនួយការធនធានមនុស្ស', 'question': 'អ្នកទើបដឹងថាបានផ្ញើអ៊ីមែលភ្ជាប់ឯកសារបុគ្គលិកទៅអ្នកទទួលខុស។ តើអ្នកនឹងធ្វើអ្វីភ្លាមៗ ហើយតាមដានរឿងនេះដូចម្តេច?', 'candidate': 'ខ្ញុំនឹងប្រាប់អ្នកទទួលខុសត្រូវផ្នែកធនធានមនុស្សភ្លាម ហើយសុំអ្នកទទួលកុំបញ្ជូនអ៊ីមែលទៅអ្នកដទៃ។', 'feedback': 'ការជូនដំណឹងភ្លាម និងការសុំកុំឱ្យបញ្ជូនបន្ត គឺជាជំហានដែលអ្នកបានលើកច្បាស់។ សូមបន្ថែមថាអ្នកនឹងពិនិត្យប្រភេទព័ត៌មានក្នុងឯកសារ ដកសិទ្ធិចូលប្រសិនបើវាជាតំណ និងកត់ការឆ្លើយតបសម្រាប់អ្នកតាមដានករណី។', 'source': 'behavioral Markdown'}, {'id': 'BKH-008', 'family': 'urgent_access_request', 'role': 'បុគ្គលិកជំនួយបច្ចេកទេស', 'question': 'បុគ្គលិកថ្មីម្នាក់ត្រូវការចូលថតឯកសាររួមភ្លាមៗដើម្បីបញ្ចប់ការងារ ប៉ុន្តែសំណើរបស់គាត់មិនទាន់បានអនុម័ត។ តើអ្នកនឹងជួយគាត់ដោយរបៀបណា?', 'candidate': 'ខ្ញុំនឹងសួរថាគាត់ត្រូវការឯកសារណា រួចទាក់ទងម្ចាស់ថតឯកសារឱ្យអនុម័ត។ ពេលអនុម័ត ខ្ញុំនឹងឱ្យសិទ្ធិតែលើឯកសារដែលគាត់ត្រូវប្រើ។', 'feedback': 'អ្នកបានកំណត់ឯកសារដែលគាត់ត្រូវការ រកអ្នកអនុម័ត និងគិតពីសិទ្ធិដែលត្រូវផ្តល់រួចហើយ។ សូមបន្ថែមជំហានចុងក្រោយមួយ ដោយឱ្យគាត់សាកបើកឯកសារក្រោយការអនុម័ត ហើយកត់លទ្ធផលក្នុងសំណើ។', 'source': 'behavioral Markdown'}, {'id': 'BKH-010', 'family': 'consent_before_interview', 'role': 'ជំនួយការទិន្នន័យស្រាវជ្រាវ', 'question': 'ពេលជិតចាប់ផ្តើមសម្ភាសន៍ អ្នកចូលរួមបង្ហាញថាគាត់យល់ថាការថតសំឡេងជាលក្ខខណ្ឌចាំបាច់។ តើអ្នកនឹងពន្យល់ និងធ្វើយ៉ាងដូចម្តេចមុនបន្ត?', 'candidate': 'ខ្ញុំនឹងមិនចាប់ផ្តើមថតទេ។ ខ្ញុំនឹងពន្យល់ថាយើងថតដើម្បីផ្ទៀងផ្ទាត់ចំណាំ ហើយសួរថាគាត់យល់ព្រមឬអត់។', 'feedback': 'អ្នកបានផ្អាកការថត និងពន្យល់គោលបំណងមុនសួរការយល់ព្រម។ សូមបន្ថែមថាអ្នកណាអាចស្តាប់សំឡេង និងថាគាត់មានជម្រើសអ្វីបើមិនចង់ថត។ បន្ទាប់មក កត់ជម្រើសរបស់គាត់តាមនីតិវិធីរបស់គម្រោង។', 'source': 'behavioral Markdown'}, {'id': 'BKH-011', 'family': 'overlapping_deadlines', 'role': 'គ្រប់មុខតំណែង', 'question': 'អ្នកទទួលការងារបន្ទាន់ពីរពីមនុស្សពីរនាក់ ហើយការងារទាំងពីរត្រូវបញ្ចប់នៅរសៀលនេះ។ តើអ្នកនឹងកំណត់អាទិភាព និងនិយាយជាមួយអ្នកទាំងពីរដូចម្តេច?', 'candidate': 'ខ្ញុំនឹងសួរថាការងារណាមានអ្នកផ្សេងរង់ចាំ ហើយធ្វើការងារនោះមុន។ បើមិនច្បាស់ ខ្ញុំនឹងសួរអ្នកគ្រប់គ្រង។', 'feedback': 'អ្នកបានគិតពីអ្នកដែលកំពុងរង់ចាំលទ្ធផល និងដឹងថាត្រូវសួរអ្នកគ្រប់គ្រងបើអាទិភាពមិនច្បាស់។ សូមបន្ថែមថាអ្នកនឹងប្រាប់អ្នកស្នើទាំងពីរអំពីលំដាប់ការងារ និងម៉ោងប្រគល់ដែលអាចធ្វើបាន។', 'source': 'behavioral Markdown'}, {'id': 'BKH-012', 'family': 'inviting_team_input', 'role': 'គ្រប់មុខតំណែង', 'question': 'សូមរៀបរាប់ពីពេលដែលអ្នកសង្កេតឃើញថាសមាជិកម្នាក់ក្នុងក្រុមមិនទាន់មានឱកាសលើកមតិ។ តើអ្នកធ្វើអ្វី ហើយមតិរបស់គាត់មានឥទ្ធិពលលើការងារយ៉ាងដូចម្តេច?', 'candidate': 'ក្នុងគម្រោងសាលា ខ្ញុំឃើញថាមិត្តម្នាក់មិនទាន់បាននិយាយ។ ខ្ញុំស្នើឱ្យម្នាក់ៗសរសេរគំនិតក្នុងឯកសាររួម ហើយគាត់បានស្នើប្រធានបទដែលមានទិន្នន័យគ្រប់ជាង។ ក្រុមពិនិត្យប្រភព និងជ្រើសប្រធានបទនោះ។', 'feedback': 'ចម្លើយនេះគ្រប់ចំណុចសំខាន់ៗ។ អ្នកបានប្រាប់ពីស្ថានការណ៍ របៀបដែលអ្នកបើកឱកាសឱ្យក្រុមចូលរួម និងការសម្រេចចិត្តដែលបានផ្លាស់ប្តូរក្រោយទទួលមតិ។ រក្សាលំដាប់នេះពេលឆ្លើយផ្ទាល់។', 'source': 'behavioral Markdown'}], 'validation': [{'id': 'V3-DA-005-F1', 'family': 'analyst_explain_uncertainty', 'role': 'អ្នកវិភាគទិន្នន័យកម្រិតដំបូង', 'question': 'តើអ្នកធ្លាប់ប្រាប់ក្រុមថាលទ្ធផលគម្រោងមួយនៅមិនទាន់អាចយកទៅសម្រេចចិត្តបានទេ?', 'candidate': 'ខ្ញុំបានដាក់ចំនួនអ្នកឆ្លើយនៅក្រោមក្រាហ្វ។', 'feedback': '«ខ្ញុំបានដាក់ចំនួនអ្នកឆ្លើយនៅក្រោមក្រាហ្វ។» នេះជាព័ត៌មានជាក់លាក់ដែលអ្នកបានបង្ហាញ។ បន្ថែមថាចំនួនតិចនោះកំណត់ការសន្និដ្ឋានយ៉ាងដូចម្តេច និងអ្វីដែលក្រុមសម្រេចបន្ទាប់។', 'source': 'curated v3'}, {'id': 'V3-FR-004-F1', 'family': 'finance_report_signoff_correction', 'role': 'ជំនួយការរបាយការណ៍ហិរញ្ញវត្ថុ', 'question': 'តើអ្នកធ្លាប់រកឃើញថាតំណភ្ជាប់ក្នុងរបាយការណ៍បិទខែយោងទៅឯកសារចាស់ដែរឬទេ?', 'candidate': 'ខ្ញុំបានកែតំណទៅឯកសារខែនេះ។', 'feedback': '«ខ្ញុំបានកែតំណទៅឯកសារខែនេះ។» អ្នកបានកែតំណដែលខុស។ បន្ថែមពីរបៀបផ្ទៀងផ្ទាត់ថាឯកសារនោះជាកំណែអនុម័ត និងថាសរុបក្នុងរបាយការណ៍ត្រូវនឹងវា។', 'source': 'curated v3'}, {'id': 'V3-CSD-004-F1', 'family': 'service_data_channel_filter', 'role': 'ជំនួយការទិន្នន័យសេវាអតិថិជន', 'question': 'សូមលើកករណីដែលតួលេខទិញទំនិញសម្រាប់ក្រុមសេវាអតិថិជនខុស ដោយសាររបាយការណ៍ទុកការត្រងចាស់។', 'candidate': 'ខ្ញុំដកតម្រងទូរសព្ទ និងផ្ញើរបាយការណ៍ម្ដងទៀត។', 'feedback': '«ខ្ញុំដកតម្រងទូរសព្ទ និងផ្ញើរបាយការណ៍ម្ដងទៀត។» អ្នកបានកែតម្រង និងផ្ញើកំណែថ្មី។ បន្ថែមការផ្ទៀងផ្ទាត់សរុបជាមួយប្រភព និងវិធីបង្ហាញតម្រង ដើម្បីកុំឱ្យអ្នកអានយល់ច្រឡំទៀត។', 'source': 'curated v3'}, {'id': 'V3-RD-004-F1', 'family': 'research_participant_withdrawal', 'role': 'ជំនួយការទិន្នន័យស្រាវជ្រាវ', 'question': 'តើអ្នកធ្វើដូចម្តេចពេលអ្នកចូលរួមម្នាក់ស្នើដកចម្លើយស្ទង់មតិរបស់គាត់?', 'candidate': 'ខ្ញុំនឹងប្រាប់អ្នកដឹកនាំស្រាវជ្រាវសិន។', 'feedback': '«ខ្ញុំនឹងប្រាប់អ្នកដឹកនាំស្រាវជ្រាវសិន។» ការជូនដំណឹងអ្នកទទួលខុសត្រូវសមស្រប។ បន្ថែមការពិនិត្យលក្ខខណ្ឌយល់ព្រម និងប្រាប់ពីរបៀបកត់សកម្មភាពដោយរក្សាភាពសម្ងាត់។', 'source': 'curated v3'}, {'id': 'V3-HR-004-F1', 'family': 'hr_assistant_wrong_attachment', 'role': 'ជំនួយការធនធានមនុស្ស', 'question': 'តើអ្នកនឹងដោះស្រាយយ៉ាងដូចម្តេចបើផ្ញើឯកសារបុគ្គលិកខុសទៅអ្នកគ្រប់គ្រង?', 'candidate': 'ខ្ញុំនឹងសុំអ្នកទទួលកុំចែកចាយឯកសារនោះ។', 'feedback': '«ខ្ញុំនឹងសុំអ្នកទទួលកុំចែកចាយឯកសារនោះ។» អ្នកបានគិតពីការកាត់បន្ថយការចែកចាយបន្ត។ បន្ថែមការជូនដំណឹងអ្នកទទួលខុសត្រូវ និងការផ្ទៀងផ្ទាត់មុនផ្ញើកំណែត្រឹមត្រូវ។', 'source': 'curated v3'}, {'id': 'V3-IT-004-F1', 'family': 'it_support_avoid_jargon', 'role': 'បុគ្គលិកជំនួយបច្ចេកទេស', 'question': 'តើអ្នកធ្លាប់ពន្យល់បញ្ហាកុំព្យូទ័រឱ្យអ្នកដែលមិនសូវស្គាល់ពាក្យបច្ចេកទេសដែរឬទេ?', 'candidate': 'ខ្ញុំប្រាប់គាត់តាមឈ្មោះប៊ូតុងដែលឃើញលើអេក្រង់។', 'feedback': '«ខ្ញុំប្រាប់គាត់តាមឈ្មោះប៊ូតុងដែលឃើញលើអេក្រង់។» ការប្រើឈ្មោះប៊ូតុងធ្វើឱ្យជំហានងាយតាម។ បន្ថែមរបៀបដែលអ្នកផ្ទៀងផ្ទាត់ថាគាត់អាចធ្វើបានដោយខ្លួនឯង។', 'source': 'curated v3'}], 'test': [{'id': 'V3-MD-005-F1', 'family': 'marketing_data_metric_disagreement', 'role': 'ជំនួយការទិន្នន័យទីផ្សារ', 'question': 'តើអ្នកធ្លាប់ពិភាក្សាជាមួយក្រុមដែលចង់ប្រើតួលេខចុចដើម្បីបញ្ជាក់ថាយុទ្ធនាការលក់បានជោគជ័យដែរឬទេ?', 'candidate': 'ខ្ញុំបង្ហាញចំនួនចុចជាមួយចំនួនអ្នកទិញ។'}, {'id': 'V3-HRR-005-F1', 'family': 'hr_reporting_small_group_privacy', 'role': 'ជំនួយការរបាយការណ៍ធនធានមនុស្ស', 'question': 'តើអ្នកដោះស្រាយដូចម្តេចពេលក្រុមមួយសុំរបាយការណ៍ឈប់សម្រាកលម្អិតដែលអាចឱ្យគេស្គាល់បុគ្គលិកម្នាក់ៗ?', 'candidate': 'ខ្ញុំនឹងផ្ដល់តែចំនួនឈប់សម្រាកសរុបតាមថ្ងៃ។'}, {'id': 'V3-OD-005-F1', 'family': 'operations_data_different_shift_hours', 'role': 'ជំនួយការទិន្នន័យប្រតិបត្តិការ', 'question': 'តើអ្នកដោះស្រាយដូចម្តេចពេលអ្នកគ្រប់គ្រងប្រៀបធៀបចំនួនការងារបញ្ចប់រវាងវេនដែលមានម៉ោងធ្វើការខុសគ្នា?', 'candidate': 'ខ្ញុំនឹងប្រៀបធៀបការងារបញ្ចប់ក្នុងមួយម៉ោង។'}, {'id': 'V3-CS-006-F1', 'family': 'service_unavailable_exchange', 'role': 'បុគ្គលិកសេវាអតិថិជន', 'question': 'សូមលើកករណីមួយដែលអតិថិជនចង់ប្តូរទំនិញ ប៉ុន្តែហាងអស់ម៉ូដែលដែលគាត់ចង់បាន។', 'candidate': 'ខ្ញុំបានសួរសាខាផ្សេងថាមានម៉ូដែលដែលគាត់ចង់បានឬអត់។'}, {'id': 'V3-DM-005-F1', 'family': 'digital_inaccessible_image', 'role': 'ជំនួយការទីផ្សារឌីជីថល', 'question': 'សូមលើកបទពិសោធន៍ដែលអ្នកកែមាតិកា ព្រោះអ្នកមើលខ្លះអានព័ត៌មានសំខាន់ក្នុងរូបមិនបាន។', 'candidate': 'ខ្ញុំបានដាក់ម៉ោង និងទីតាំងក្នុងអត្ថបទបង្ហោះផង។'}, {'id': 'V3-ALL-005-F1', 'family': 'all_role_receive_critical_feedback', 'role': 'គ្រប់មុខតំណែង', 'question': 'សូមរៀបរាប់ពីមតិកែលម្អមួយដែលអ្នកទទួលបាន ហើយបានយកទៅផ្លាស់ប្តូររបៀបធ្វើការ។', 'candidate': 'ខ្ញុំបានបន្ថែមឈ្មោះអ្នកទទួលខុសត្រូវនៅក្នុងចំណាំប្រជុំ។'}, {'id': 'V3-ALL-005-F2', 'family': 'all_role_receive_critical_feedback', 'role': 'គ្រប់មុខតំណែង', 'question': 'សូមរៀបរាប់ពីមតិកែលម្អមួយដែលអ្នកទទួលបាន ហើយបានយកទៅផ្លាស់ប្តូររបៀបធ្វើការ។', 'candidate': 'ក្រុមប្រាប់ថាចំណាំប្រជុំមិនមានថ្ងៃកំណត់។ ខ្ញុំបន្ថែមឈ្មោះអ្នកទទួលខុសត្រូវ និងថ្ងៃកំណត់លើភារកិច្ចនីមួយៗ។ ក្រុមតាមការងារបានងាយនៅប្រជុំបន្ទាប់។'}]}

import json
import math
import os
from pathlib import Path
import random
import subprocess
import time
from contextlib import nullcontext

import torch
import torch.nn.functional as F
from huggingface_hub import snapshot_download
from peft import LoraConfig, get_peft_model, get_peft_model_state_dict, set_peft_model_state_dict
from transformers import AutoConfig, AutoModelForImageTextToText, AutoTokenizer
import peft
import transformers

ROOT = Path(os.environ.get("SAMPHEAS_FEEDBACK_OUTPUT", "/content/sampheas_gemma_feedback"))
ROOT.mkdir(parents=True, exist_ok=True)
MODEL_ID = "unsloth/gemma-4-E4B-it-unsloth-bnb-4bit"
REVISION = "6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2"
SEED = 42
EPOCHS = 2
MICRO_BATCHES = 2
LEARNING_RATE = 8e-5
VALIDATE_EVERY = 9
MAX_LENGTH = 896
MAX_REPLY_TOKENS = 180
SYSTEM = (
    "អ្នកជាអ្នកបង្វឹកសម្ភាសន៍ការងារ។ ផ្ដល់មតិខ្លីជាភាសាខ្មែរលើចម្លើយរបស់បេក្ខជន។ "
    "ចាប់ផ្ដើមពីចំណុចជាក់លាក់ដែលបេក្ខជនបានលើករួច។ "
    "បើនៅខ្វះ សូមណែនាំចំណុចសំខាន់ដែលគាត់មិនទាន់ប្រាប់ ឬកែតែចំណុចខុស។ "
    "បើចម្លើយគ្រប់គ្រាន់ សូមបញ្ជាក់ថាគ្រប់គ្រាន់។ "
    "កុំសន្មតសកម្មភាពដែលបេក្ខជនមិនបាននិយាយ ហើយកុំសុំឱ្យគាត់និយាយចំណុចដដែលម្តងទៀត។"
)
TEST_PROMPTS = tuple(DATA["test"])
GPU = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True).strip()
assert "Tesla T4" in GPU, GPU
seeded = random.Random(SEED)
torch.manual_seed(SEED)
torch.cuda.manual_seed_all(SEED)
device = torch.device("cuda:0")
state_file = ROOT / "feedback-results.json"
spec = {
    "model": MODEL_ID, "revision": REVISION, "gpu": GPU, "dtype": "NF4 with float16 compute",
    "transformers": transformers.__version__, "peft": peft.__version__, "attention": "eager",
    "dataset_sha256": DATASET_SHA256, "counts": {k: len(v) for k,v in DATA.items()},
    "epochs": EPOCHS, "gradient_accumulation": MICRO_BATCHES, "learning_rate": LEARNING_RATE,
    "lora_rank": 8, "lora_alpha": 16, "seed": SEED, "max_reply_tokens": MAX_REPLY_TOKENS,
}
state = {"spec": spec, "history": [], "before": {}, "after": {}}
if state_file.is_file():
    state = json.loads(state_file.read_text(encoding="utf-8"))
    if state["spec"] != spec:
        raise RuntimeError("The checkpoint and new runtime do not match.")

def save_state():
    path = state_file.with_suffix(".tmp")
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    path.replace(state_file)

snapshot = (ROOT/"snapshot.txt").read_text().strip()
assert Path(snapshot).name == REVISION
tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
tokenizer.padding_side = "left"

def prompt(row):
    return tokenizer.apply_chat_template(
        [{"role": "system", "content": SYSTEM},
         {"role": "user", "content": (
             f"មុខតំណែង៖ {row['role']}\nសំណួរសម្ភាសន៍៖ {row['question']}\nចម្លើយរបស់បេក្ខជន៖ {row['candidate']}"
         )}],
        tokenize=False, add_generation_prompt=True, enable_thinking=False,
    )

end = tokenizer.convert_tokens_to_ids("<turn|>")
assert end is not None and end != tokenizer.unk_token_id
def prepare(row):
    inputs = tokenizer.encode(prompt(row), add_special_tokens=False)
    targets = tokenizer.encode(row["feedback"], add_special_tokens=False) + [end]
    if len(inputs)+len(targets) > MAX_LENGTH or not targets[:-1]:
        raise ValueError(f"Training example {row['id']} cannot be used in full.")
    return inputs, targets

train = [prepare(row) for row in DATA["train"]]
valid = [prepare(row) for row in DATA["validation"]]
assert len(train)==35 and len(valid)==6 and len(TEST_PROMPTS)==7
assert all("feedback" not in row for row in TEST_PROMPTS)
print("Prepared training and validation tokens without truncating any examples.", flush=True)
config = AutoConfig.from_pretrained(snapshot, local_files_only=True)
config.quantization_config["bnb_4bit_compute_dtype"] = "float16"
print(f"Loading Gemma on {GPU}.", flush=True)
base = AutoModelForImageTextToText.from_pretrained(
    snapshot, config=config, local_files_only=True, device_map={"": "cuda:0"},
    dtype=torch.float16, attn_implementation="eager",
).eval()
assert base.is_loaded_in_4bit

def generate_set(model, name):
    for start in range(0,len(TEST_PROMPTS),3):
        batch=[row for row in TEST_PROMPTS[start:start+3] if row["id"] not in state[name]]
        if not batch:
            continue
        inputs = tokenizer([prompt(row) for row in batch], add_special_tokens=False,
                           return_tensors="pt", padding=True).to(device)
        with torch.inference_mode():
            output = model.generate(
                **inputs, use_cache=True, do_sample=False, max_new_tokens=MAX_REPLY_TOKENS,
                pad_token_id=tokenizer.pad_token_id,
            )
        for row, generation in zip(batch,output[:,inputs.input_ids.shape[-1]:].tolist(),strict=True):
            tokens = [token for token in generation if token != tokenizer.pad_token_id]
            state[name][row["id"]] = {
                "reply": tokenizer.decode(tokens, skip_special_tokens=True).strip(),
                "generated_tokens": len(tokens), "token_cap": len(tokens)==MAX_REPLY_TOKENS,
            }
            save_state()
            print(f"Saved {name} {row['id']}",flush=True)


torch.cuda.empty_cache()

layers = base.config.get_text_config().num_hidden_layers
names = [
    name for name,module in base.named_modules()
    if name.rsplit(".",1)[-1] in {"q_proj","o_proj"} and ".language_model.layers." in name
    and ".self_attn." in name and int(name.split(".layers.",1)[1].split(".",1)[0]) >= layers-12
]
assert len(names)==24, names
print("Selected attention projections:",len(names),flush=True)
base.requires_grad_(False)
base.config.use_cache=False
model = get_peft_model(
    base, LoraConfig(r=8,lora_alpha=16,lora_dropout=0.0,target_modules=names,bias="none"),
)
model.peft_config["default"].base_model_name_or_path = MODEL_ID
model.peft_config["default"].revision = REVISION
trainable = [parameter for parameter in model.parameters() if parameter.requires_grad]
assert trainable and all(p.dtype == torch.float32 for p in trainable)
state["adapter_parameters"] = sum(p.numel() for p in trainable)
state["target_modules"] = names
optimizer = torch.optim.AdamW(trainable,lr=LEARNING_RATE,weight_decay=0.0)
scaler = torch.amp.GradScaler("cuda",init_scale=64,growth_interval=2000)

def loss_fn(example):
    ids, targets=example
    words = torch.tensor([ids+targets],device=device)
    positions = torch.arange(len(ids)-1,len(ids)+len(targets)-1,device=device)
    logits = model(input_ids=words,attention_mask=torch.ones_like(words),use_cache=False,
                   logits_to_keep=positions).logits[0].float()
    assert logits.shape[0] == len(targets), logits.shape
    return F.cross_entropy(logits,torch.tensor(targets,device=device))

def validation():
    model.eval()
    weighted=0.0
    count=0
    with torch.no_grad():
        for row in valid:
            n=len(row[1])
            weighted+=float(loss_fn(row))*n
            count+=n
    return weighted/count

def adapter_cpu():
    return {name:value.detach().to("cpu").clone() for name,value in get_peft_model_state_dict(model).items()}

checkpoint = ROOT / "feedback-checkpoint.pt"
best_dir = ROOT/"gemma-feedback-adapter"
step=0
best=float("inf")
resume=None
if checkpoint.is_file():
    resume=torch.load(checkpoint,map_location="cpu",weights_only=True)
    assert resume["spec"]==spec
    set_peft_model_state_dict(model,resume["latest"])
    optimizer.load_state_dict(resume["optimizer"])
    scaler.load_state_dict(resume["scaler"])
    state["history"]=resume["history"]
    step=resume["step"]
    best=resume["best"]
    state["selected_step"] = resume["selected_step"]
    print(f"Recovered update {step} and its validation history.",flush=True)

def checkpoint_validation():
    global best
    measured=validation()
    if not math.isfinite(measured): raise RuntimeError(f"Invalid validation loss at update {step}.")
    state["history"].append({"step":step,"validation_loss":measured})
    print(f"Validation at {step}: {measured:.5f}",flush=True)
    if measured<best:
        best=measured
        state["selected_step"]=step
        model.save_pretrained(best_dir,save_embedding_layers=False)
    snapshot_state = {"spec":spec,"step":step,"history":state["history"],"best":best,
                      "selected_step":state["selected_step"],"optimizer":optimizer.state_dict(),
                      "scaler":scaler.state_dict(),"latest":adapter_cpu()}
    tmp=checkpoint.with_suffix(".tmp")
    torch.save(snapshot_state,tmp)
    tmp.replace(checkpoint)
    save_state()

if not state["history"]:
    print("Measuring validation loss before optimization.",flush=True)
    checkpoint_validation()

for epoch in range(EPOCHS):
    index=list(range(len(train)))
    seeded.shuffle(index)
    for start in range(0,len(index),MICRO_BATCHES):
        update=epoch*((len(index)+MICRO_BATCHES-1)//MICRO_BATCHES)+start//MICRO_BATCHES+1
        if update<=step:
            continue
        model.train()
        group=index[start:start+MICRO_BATCHES]
        optimizer.zero_grad(set_to_none=True)
        logged=0.0
        for offset in group:
            loss=loss_fn(train[offset])
            if not torch.isfinite(loss): raise RuntimeError(f"Non-finite training loss for sample {offset}.")
            scaler.scale(loss / len(group)).backward()
            logged += float(loss.detach())/len(group)
        scaler.unscale_(optimizer)
        norm = torch.nn.utils.clip_grad_norm_(trainable,1.0)
        if not torch.isfinite(norm) or norm<=0: raise RuntimeError(f"Invalid gradient for update {update}.")
        scaler.step(optimizer)
        scaler.update()
        step=update
        state["history"].append({"step":step,"epoch":epoch+1,"train_loss":logged,"grad_norm":float(norm),"rows":len(group)})
        save_state()
        print(f"Update {step}: training loss {logged:.5f}",flush=True)
        if step%VALIDATE_EVERY==0:
            checkpoint_validation()

total_steps = EPOCHS*((len(train)+MICRO_BATCHES-1)//MICRO_BATCHES)
assert step==total_steps
if not any(row["step"]==step and "validation_loss" in row for row in state["history"]):
    checkpoint_validation()
from safetensors.torch import load_file
set_peft_model_state_dict(model,load_file(best_dir/"adapter_model.safetensors"))
model.eval()
from hashlib import sha256
state["adapter_sha256"]=sha256((best_dir/"adapter_model.safetensors").read_bytes()).hexdigest()
assert all(torch.equal(v,load_file(best_dir/"adapter_model.safetensors")[k]) for k,v in adapter_cpu().items())
base.gradient_checkpointing_disable()
torch.cuda.empty_cache()
print(f"Selected update {state['selected_step']}.",flush=True)
state["best_validation_loss"]=best
state["completed_updates"]=step
save_state()
base.config.use_cache=True
with model.disable_adapter():
    print("Generating held-out replies with original weights.",flush=True)
    generate_set(model,"before")
print("Generating held-out replies with selected adapter.",flush=True)
generate_set(model,"after")
state["completed_updates"]=step
state["best_validation_loss"]=best
state["peak_gpu_reserved_mib"]=round(torch.cuda.max_memory_reserved()/(1024**2))
save_state()
print(f"Complete: {step} optimizer updates and {len(state['after'])} held-out pairs.",flush=True)
