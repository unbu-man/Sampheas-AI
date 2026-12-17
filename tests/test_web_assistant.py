import unittest

from sampheas_ai.web import CareerReply, InterviewQuestion, assistant_answer, assistant_career, assistant_roles


class AssistantStarterTests(unittest.TestCase):
    def test_each_khmer_career_title_resolves_to_its_own_practice(self):
        for role in assistant_roles():
            with self.subTest(role=role["id"]):
                reply = assistant_career(CareerReply(text=f"ខ្ញុំចង់ធ្វើការជា{role['khmer']}។"))
                self.assertEqual(reply["role"], role)

    def test_recognizes_career_written_in_a_sentence(self):
        examples = {
            "ខ្ញុំចង់ដាក់ពាក្យជាអ្នកវិភាគ ទិន្នន័យ។": "junior_data_analyst",
            "ខ្ញុំចង់ធ្វើការខាងសេវាកម្មអតិថិជន។": "customer_service",
            "ខ្ញុំត្រៀមសម្ភាសន៍ផ្នែករបាយការណ៍ធនធានមនុស្ស។": "hr_reporting_assistant",
            "ខ្ញុំចង់ធ្វើការផ្នែកគាំទ្រ IT។": "it_support_staff",
            "បុគ្គលិកឃាំង": "warehouse_assistant",
        }
        for text, expected in examples.items():
            with self.subTest(role=expected):
                reply = assistant_career(CareerReply(text=text))
                self.assertEqual(reply["role"]["id"], expected)
                self.assertEqual(len(reply["role"]["starters"]), 3)

    def test_unclear_or_multiple_careers_prompt_clarification(self):
        unknown = assistant_career(CareerReply(text="ខ្ញុំចង់ដាក់ពាក្យធ្វើការជាមេចុងភៅ។"))
        self.assertIsNone(unknown["role"])
        self.assertIn("ប្រាប់ឈ្មោះមុខតំណែង", unknown["message"])

        ambiguous = assistant_career(CareerReply(text="ខ្ញុំចង់ហាត់សម្រាប់ HR Assistant ឬ HR Reporting Assistant។"))
        self.assertIsNone(ambiguous["role"])
        self.assertIn("ជំនួយការធនធានមនុស្ស", ambiguous["message"])
        self.assertIn("ជំនួយការរបាយការណ៍ធនធានមនុស្ស", ambiguous["message"])

    def test_recognizes_new_khmer_typos_without_guessing_unrelated_roles(self):
        examples = {
            "បុគ្គលិកឃ្លាង": "warehouse_assistant",
            "ខ្ញុំចង់ដាក់ពាក្យជាអ្នកវិភាគទិន្ននយ។": "junior_data_analyst",
            "គណនេយករ": "accountant",
        }
        for text, expected in examples.items():
            with self.subTest(role=expected):
                result = assistant_career(CareerReply(text=text))
                self.assertEqual(result["role"]["id"], expected)

        for text in ("បុគ្គលិកអនាម័យ", "ជំនួយការទិន្នន័យ"):
            with self.subTest(unclear=text):
                result = assistant_career(CareerReply(text=text))
                self.assertIsNone(result["role"])

    def test_full_khmer_title_typo_takes_priority_over_shorter_role(self):
        for text, expected_role, expected_prefix in (
            ("ជំនួយការរបាយការធនធានមនុស្ស", "hr_reporting_assistant", "V3-HRR"),
            ("ខ្ញុំចង់ធ្វើការជាជំនួយការទិន្ននយសេវាអតិថិជន។",
             "customer_service_data_assistant", "V3-CSD"),
        ):
            with self.subTest(role=expected_role):
                result = assistant_career(CareerReply(text=text))
                role = result["role"]
                self.assertEqual(role["id"], expected_role)
                sources = set()
                for starter in role["starters"]:
                    reply = assistant_answer(InterviewQuestion(role_id=role["id"], question=starter["question"]))
                    sources.update(source["id"] for source in reply["sources"])
                self.assertEqual(sources, {f"{expected_prefix}-{index:03}" for index in range(1, 4)})

    def test_starters_are_specific_to_the_selected_career(self):
        roles = {role["id"]: role for role in assistant_roles()}
        for role_id, expected_sources in (
            ("junior_data_analyst", {"DA-001", "DA-003", "DA-007"}),
            ("hr_assistant", {"V3-HR-001", "V3-HR-002", "V3-HR-003"}),
            ("warehouse_assistant", {"V3-WH-001", "V3-WH-002", "V3-WH-003"}),
        ):
            with self.subTest(role=role_id):
                starters = roles[role_id]["starters"]
                self.assertEqual({starter["category"] for starter in starters},
                                 {"general", "behavioral", "technical"})
                sources = set()
                for starter in starters:
                    reply = assistant_answer(InterviewQuestion(role_id=role_id, question=starter["question"]))
                    self.assertEqual(reply["status"], "answered")
                    sources.update(source["id"] for source in reply["sources"])
                self.assertEqual(sources, expected_sources)
