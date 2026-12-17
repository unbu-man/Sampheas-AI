import unittest

from sampheas_ai.assistant import InterviewAssistant, load_assistant
from sampheas_ai.verified_procedures import date_answer, handoff_answer, missing_value_answer


class VerifiedProcedureTests(unittest.TestCase):
    def test_source_format_converts_same_raw_date_differently(self):
        answer = date_answer(
            "ប្រភព A ប្រើ DD/MM/YYYY។ ប្រភព B ប្រើ MM/DD/YYYY។ ទាំងពីរមាន 07/10/2029។",
            ambiguous=False,
        )
        self.assertIn("ប្រភព A `07/10/2029` → `2029-10-07`", answer)
        self.assertIn("ប្រភព B `07/10/2029` → `2029-07-10`", answer)
        self.assertIn("ជួរឈរកាលបរិច្ឆេទ ISO ដាច់ដោយឡែក", answer)

    def test_unknown_source_never_turns_an_ambiguous_date_into_one_answer(self):
        answer = date_answer("កំណត់ត្រាមាន 23/08/2029 និង 02/08/2029 មិនទាន់ដឹងទម្រង់។", ambiguous=True)
        self.assertIn("`2029-08-23`", answer)
        self.assertIn("`2029-02-08` ឬ `2029-08-02`", answer)
        self.assertIn("ទុកជួរឈរ ISO ឱ្យនៅទទេ", answer)

    def test_missing_income_keeps_blank_and_includes_verified_zero(self):
        answer = missing_value_answer(
            "មាន ៤ ជួរ។ តម្លៃដែលផ្ទៀងផ្ទាត់បានគឺ 0 ដុល្លារ,300 ដុល្លារ,1,200 ដុល្លារ។ "
            "មួយជួរនៅទទេ។"
        )
        self.assertIn("មធ្យម = 1500 ÷ 3 = 500 ដុល្លារ", answer)
        self.assertIn("1 ជួរខ្វះ", answer)
        self.assertIn("ទុកជួរដែលមិនទាន់ផ្ទៀងផ្ទាត់ឱ្យនៅទទេ", answer)

    def test_handoff_preserves_the_deadline_without_inventing_a_completed_step(self):
        answer = handoff_answer(
            "អ្នកដឹកទំនិញសន្យាផ្ញើបង្កាន់ដៃមុនម៉ោង 17:50។ ត្រូវកត់អ្វីសម្រាប់វេនបន្ទាប់?"
        )
        self.assertIn("17:50", answer)
        self.assertIn("សុំឱ្យគាត់បញ្ជាក់ថាបានទទួល", answer)
        self.assertIn("ទាក់ទងអ្នកដឹកទំនិញម្ដងទៀត", answer)
        self.assertNotIn("ហត្ថលេខា", answer)

    def test_assistant_uses_procedure_only_for_matching_questions(self):
        reference = load_assistant("legacy")
        old = InterviewAssistant(reference.references, retrieval="legacy", verified_examples=True)
        new = InterviewAssistant(reference.references, retrieval="legacy", verified_examples=True,
                                 verified_procedures=True)
        targeted = "បើតារាងចំណូលមានជួរ ០ និងជួរទទេ តើគណនាមធ្យមដោយបំពេញសូន្យបានទេ?"
        before = old.prepare(targeted, "junior_data_analyst")
        after = new.prepare(targeted, "junior_data_analyst")
        self.assertTrue(before.messages)
        self.assertIsNone(after.messages)
        self.assertEqual(after.context, before.context)
        self.assertIn("រាប់បញ្ចូលសូន្យពិត", after.fallback["answer"])
        sql = "សរសេរ SQL រាប់សំណើគ្រប់សាខា រួមទាំងសាខាដែលគ្មានសំណើ។"
        self.assertEqual(new.prepare(sql, "junior_data_analyst"), old.prepare(sql, "junior_data_analyst"))
