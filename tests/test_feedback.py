import csv
import json
import unittest
from pathlib import Path

from sampheas_ai.feedback import QUESTION_BANK, load_feedback_engine


FIXTURES = json.loads(Path(__file__).with_name("feedback_cases.json").read_text(encoding="utf-8"))


class FeedbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = load_feedback_engine()

    def check_case(self, case):
        result = self.engine.assess(case["question_id"], case["answer"])
        self.assertEqual(result["status"], case.get("status", "coaching"))
        self.assertTrue(set(case.get("matched", [])) <= set(result["matched_checks"]))
        self.assertTrue(set(case.get("unconfirmed", [])) <= set(result["unconfirmed_checks"]))
        for cue in case["guidance"]:
            self.assertIn(cue, result["feedback"])
        quotes = [item["quote"] for item in result["evidence"]]
        if "evidence" in case:
            self.assertTrue(any(case["evidence"] in quote for quote in quotes))
        else:
            self.assertEqual(quotes, [])
        for quote in quotes:
            self.assertIn(quote, case["answer"])
        self.assertLessEqual(len(result["feedback"]), 750)

    def test_chart_work_and_finding_are_distinct(self):
        from sampheas_ai.feedback import load_v3_practice_engine
        v3 = load_v3_practice_engine()
        for text, project, finding in [
            ("ខ្ញុំបានបង្កើតក្រាហ្វការលក់តាមសាខា រួចឃើញថាសាខាទីពីរលក់បានតិច។", True, True),
            ("ខ្ញុំធ្វើក្រាហ្វការលក់រៀងរាល់សប្ដាហ៍។", True, False),
            ("ខ្ញុំចង់រៀនធ្វើក្រាហ្វការលក់ក្នុង Excel។", False, False),
            ("ខ្ញុំមិនបានធ្វើក្រាហ្វការលក់ទេ។", False, False),
        ]:
            with self.subTest(text=text):
                self.assertEqual("project" in v3.assess("V3-DA-001",text)["matched_checks"], project)
                self.assertEqual("experience" in self.engine.assess("DA-002",text)["matched_checks"], finding)

    def test_previous_comparison_cases(self):
        for case in FIXTURES["previous_cases"]:
            with self.subTest(case=case["id"]):
                self.check_case(case)

    def test_fresh_answers(self):
        for case in FIXTURES["new_cases"]:
            with self.subTest(case=case["id"]):
                self.check_case(case)

    def test_missing_values_suggests_only_the_unconfirmed_step(self):
        answer = (
            "ខ្ញុំនឹងពិនិត្យវិក្កយបត្រដើម ដើម្បីរកតម្លៃលក់ដែលបាត់។ "
            "បើរកមិនឃើញ ខ្ញុំនឹងទុកវាឱ្យនៅទទេ ហើយបញ្ជាក់ក្នុងរបាយការណ៍ថាទិន្នន័យខ្វះប៉ុន្មានជួរ។"
        )
        partial = self.engine.assess("DA-006", answer)
        self.assertEqual(partial["matched_checks"], ["check_source", "measure_missing", "report_missing"])
        self.assertEqual(partial["unconfirmed_checks"], ["check_pattern"])
        prefix, suggestion = partial["feedback"].rsplit("។ ", 1)
        self.assertIn("ការបញ្ជាក់ចំនួនជួរ", prefix)
        self.assertIn("របាយការណ៍", prefix)
        self.assertEqual(suggestion, "បន្ថែមថាអ្នកនឹងពិនិត្យថាតម្លៃលក់ខ្វះច្រើននៅថ្ងៃណា ឬនៅសាខាណាមួយ។")

        complete = self.engine.assess("DA-006", answer + " ខ្ញុំនឹងរាប់ជួរដែលខ្វះតាមថ្ងៃ និងសាខា។")
        self.assertEqual(complete["unconfirmed_checks"], [])
        self.assertNotIn(suggestion, complete["feedback"])
        self.assertTrue(complete["feedback"].endswith("អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗនៃសំណួរនេះ។"))

    def test_sql_feedback_recognizes_an_explicit_join_key(self):
        answer = (
            "ខ្ញុំនឹងប្រើ LEFT JOIN ពីតារាង customers ទៅតារាង orders តាម customer_id។ "
            "បន្ទាប់មក ខ្ញុំនឹងដាក់ WHERE orders.order_id IS NULL "
            "ដើម្បីយកតែអតិថិជនដែលមិនធ្លាប់បញ្ជាទិញ។"
        )
        complete = self.engine.assess("DA-007", answer)
        self.assertEqual(complete["status"], "coaching")
        self.assertEqual(complete["matched_checks"], ["anti_join_method", "unmatched_only", "customer_join_key"])
        self.assertEqual(complete["unconfirmed_checks"], [])
        self.assertTrue(complete["feedback"].endswith("អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗនៃសំណួរនេះ។"))

        partial = self.engine.assess("DA-007", answer.replace(" តាម customer_id", ""))
        self.assertEqual(partial["unconfirmed_checks"], ["customer_join_key"])
        self.assertTrue(partial["feedback"].endswith("បញ្ជាក់ថា customer_id ជាលេខសម្គាល់ដែលប្រើផ្គូផ្គងតារាងទាំងពីរ។"))

    def test_duplicate_order_feedback_recognizes_row_and_invoice_checks(self):
        row_check = "ខ្ញុំនឹងពិនិត្យថាជួរនីមួយៗតំណាងឱ្យមុខទំនិញក្នុងការបញ្ជាទិញ ឬជាទិន្នន័យស្ទួន។"
        invoice_check = (
            "ខ្ញុំនឹងប្រៀបធៀបលេខកូដទំនិញ បរិមាណ និងតម្លៃ រួចផ្ទៀងផ្ទាត់ជាមួយវិក្កយបត្រដើម "
            "មុនលុបតែជួរដែលស្ទួនពិតប្រាកដ។"
        )
        complete = self.engine.assess("DA-008", f"{row_check} {invoice_check}")
        self.assertEqual(complete["matched_checks"], ["row_grain", "verify_duplicate"])
        self.assertEqual(complete["unconfirmed_checks"], [])
        self.assertTrue(complete["feedback"].endswith("អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗនៃសំណួរនេះ។"))
        self.assertEqual(self.engine.assess("DA-008", row_check)["unconfirmed_checks"], ["verify_duplicate"])

    def test_all_dataset_examples_have_literal_evidence(self):
        path = QUESTION_BANK.with_name("mock_interview_feedback.csv")
        with path.open(encoding="utf-8-sig", newline="") as source:
            examples = list(csv.DictReader(source, strict=True))
        self.assertEqual(len(examples), 90)
        for row in examples:
            with self.subTest(case=row["feedback_id"]):
                output = self.engine.assess(row["question_id"], row["candidate_answer"])
                self.assertTrue(output["evidence"])
                for evidence in output["evidence"]:
                    self.assertIn(evidence["quote"], row["candidate_answer"])
                if row["answer_level"] == "strong":
                    self.assertEqual(output["status"], "coaching")
                    self.assertFalse(output["unconfirmed_checks"])

    def test_question_id_is_authoritative(self):
        original = "ខ្ញុំសុំឱ្យអ្នកផ្គត់ផ្គង់ផ្ញើវិក្កយបត្រ។ ខ្ញុំប្រាប់អ្នកត្រួតពិនិត្យពីឯកសារខ្វះ។"
        result = self.engine.assess("AC-004", original)
        self.assertEqual(result["topic"], "month_end_deadline")
        self.assertIn("report_outstanding", result["matched_checks"])
        self.assertNotEqual(self.engine.assess("AC-007", original)["feedback"], result["feedback"])
        with self.assertRaisesRegex(ValueError, "Unknown interview question ID"):
            self.engine.assess("AC-999", original)


if __name__ == "__main__":
    unittest.main()
