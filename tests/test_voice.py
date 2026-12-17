import unittest
from importlib.util import find_spec

from sampheas_ai import web
from sampheas_ai.feedback import load_feedback_engine
from sampheas_ai.khmer_terms import resolve_accounting_terms
from sampheas_ai.voice import OPENING_LINES, QUESTION_ID, assess_first_answer, assess_follow_up, next_prompt, prompt, spoken_reply


class VoiceInterviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = load_feedback_engine()

    def test_follow_up_uses_the_confirmed_answer(self):
        first = (
            "ខ្ញុំនឹងពិនិត្យវិក្កយបត្រដើម។ "
            "ខ្ញុំនឹងបញ្ជាក់ក្នុងរបាយការណ៍ថាទិន្នន័យខ្វះប៉ុន្មានជួរ។"
        )
        question = prompt()
        self.assertEqual(question, {"id": QUESTION_ID, "text": " ".join(OPENING_LINES)})
        assessment = self.engine.assess(QUESTION_ID, first)
        next_question = next_prompt(assessment)
        self.assertEqual(next_question["id"], "check_pattern")
        reply_text = spoken_reply(assessment, next_question)
        self.assertIn("ការផ្ទៀងផ្ទាត់ជាមួយប្រភពដើម", reply_text)
        self.assertTrue(reply_text.endswith(next_question["text"]))
        self.assertNotIn(first, reply_text)

        reply = "ខ្ញុំនឹងរាប់ជួរដែលខ្វះតាមថ្ងៃ និងសាខា។"
        follow_up = assess_follow_up(self.engine, "check_pattern", reply)
        self.assertEqual(follow_up["status"], "coaching")
        self.assertIn(reply.rstrip("។"), follow_up["feedback"])
        self.assertIn("ការពិនិត្យលំនាំ", spoken_reply(follow_up, None))

        assessment = self.engine.assess(QUESTION_ID, first + " " + reply)
        self.assertEqual(next_prompt(assessment)["id"], "compare_branches")
        impact = "សាខាដែលខ្វះទិន្នន័យមើលទៅដូចជាលក់តិចជាងការពិត។"
        self.assertEqual(assess_follow_up(self.engine, "compare_branches", impact)["status"], "coaching")

    def test_follow_up_handles_missing_and_incorrect_details(self):
        self.assertEqual(assess_follow_up(self.engine, "check_pattern", "")["status"], "answer_needed")
        off_topic = assess_follow_up(self.engine, "check_pattern", "ខ្ញុំនឹងគូរក្រាហ្វ។")
        self.assertEqual(off_topic["status"], "needs_detail")
        self.assertIn("សាខា", off_topic["feedback"])
        wrong = assess_follow_up(self.engine, "check_pattern", "ខ្ញុំនឹងបំពេញ 0 លើក្រឡាខ្វះទាំងអស់។")
        self.assertEqual(wrong["status"], "needs_correction")

    def test_follow_up_can_build_on_a_check_with_an_unclear_source(self):
        first = "ខ្ញុំនឹងពិនិត្យទិន្នន័យដើម្បីរកតម្លៃលក់ដែលបាត់។"
        assessment = assess_first_answer(self.engine, first)
        self.assertIn("check_source", assessment["unconfirmed_checks"])
        self.assertNotIn("វិក្កយបត្រ", assessment["feedback"])
        next_question = next_prompt(assessment)
        self.assertEqual(next_question["id"], "measure_missing")
        self.assertIn("ការពិនិត្យរកតម្លៃលក់ដែលខ្វះ", spoken_reply(assessment, next_question))

        denied = "ខ្ញុំមិនពិនិត្យទិន្នន័យដើម្បីរកតម្លៃលក់ដែលបាត់ទេ។"
        denied_assessment = assess_first_answer(self.engine, denied)
        self.assertEqual(next_prompt(denied_assessment)["id"], "check_source")

    def test_duplicate_order_scenario_asks_for_verification_after_row_meaning(self):
        first = "ខ្ញុំនឹងពិនិត្យថាជួរនីមួយៗអាចជាមុខទំនិញមួយក្នុងការបញ្ជាទិញ។"
        initial = web.voice_answer(web.VoiceAnswer(question_id="DA-008", answer=first))
        self.assertEqual(initial["follow_up"]["id"], "verify_duplicate")
        self.assertIn("អ្វីដែលជួរនីមួយៗតំណាងឱ្យ", initial["spoken_reply"])

        verify = "ខ្ញុំនឹងផ្ទៀងផ្ទាត់លេខបញ្ជាទិញ និងលេខសម្គាល់ជួរជាមួយវិក្កយបត្រ។"
        result = web.voice_answer(web.VoiceAnswer(question_id="DA-008", first_answer=first, answer=verify))
        self.assertIsNone(result["follow_up"])
        self.assertIn("ការផ្ទៀងផ្ទាត់ជួរដែលសង្ស័យថាស្ទួន", result["feedback"])

        report = "ក្រោយលុប ខ្ញុំនឹងប្រៀបធៀបតួលេខលក់សរុបពីមុននិងក្រោយ។"
        ready = assess_first_answer(self.engine, first + verify, "DA-008")
        self.assertEqual(next_prompt(ready)["id"], "audit_duplicates")
        self.assertIsNone(next_prompt(assess_first_answer(self.engine, first + verify + report, "DA-008")))

        risky = "ខ្ញុំនឹងលុបជួរដែលមានលេខដូចគ្នាទាំងអស់។"
        result = web.voice_answer(web.VoiceAnswer(question_id="DA-008", answer=risky))
        self.assertEqual(result["status"], "needs_correction")
        self.assertIn("ការបញ្ជាទិញមួយអាចមានទំនិញច្រើនជួរ", result["spoken_reply"])

    def test_sales_drop_scenario_builds_on_the_first_answer(self):
        compare = "ខ្ញុំនឹងពិនិត្យថាទិន្នន័យគ្រប់សម្រាប់ខែទាំងពីរ។"
        segment = "ខ្ញុំនឹងប្រៀបធៀបការលក់តាមសាខា។"
        reason = "ខ្ញុំនឹងឆែកកំណត់ត្រាស្តុកថាថ្ងៃណាអស់ស្តុក។"
        initial = web.voice_answer(web.VoiceAnswer(question_id="DA-009", answer=compare))
        self.assertEqual(initial["follow_up"]["id"], "segment_and_check")
        self.assertEqual(next_prompt(assess_first_answer(self.engine, segment, "DA-009"))["id"], "comparable_period")

        first = compare + segment
        initial = web.voice_answer(web.VoiceAnswer(question_id="DA-009", answer=first))
        self.assertEqual(initial["follow_up"]["id"], "test_sales_cause")
        result = web.voice_answer(web.VoiceAnswer(question_id="DA-009", first_answer=first, answer=reason))
        self.assertEqual(result["status"], "coaching")
        self.assertIn("មូលហេតុ", result["feedback"])
        self.assertIsNone(web.voice_answer(web.VoiceAnswer(question_id="DA-009", answer=first + reason))["follow_up"])

    @unittest.skipUnless(find_spec("numpy") is not None, "Voice dependencies are optional")
    def test_invoice_bias_requires_an_acoustic_margin_and_keeps_known_receipts(self):
        import numpy as np

        tokens = ("<blank>", "<unk>", "<s>", "</s>", "<pad>", "ពិនិត្យ", "សាក",
                  "ដើម", "បង្កាន់ដៃ", "វិក្កយបត្រ")
        frames = np.full((9, len(tokens)), -12.0)
        frames[:, 0] = 0.0
        frames[4, 6] = 3.0
        frames[4, 9] = 2.7
        frames[4, 8] = -4.8
        self.assertEqual(resolve_accounting_terms(frames, tokens, [5, 6, 7], [1, 4, 7]), "ពិនិត្យវិក្កយបត្រដើម")
        self.assertEqual(resolve_accounting_terms(frames, tokens, [5, 8, 7], [1, 4, 7]), "ពិនិត្យបង្កាន់ដៃដើម")

        frames[4, 8] = 2.4
        self.assertEqual(resolve_accounting_terms(frames, tokens, [5, 6, 7], [1, 4, 7]), "ពិនិត្យសាកដើម")
        frames[4, 8] = -5.0
        frames[4, 6] = 17.0
        self.assertEqual(resolve_accounting_terms(frames, tokens, [5, 6, 7], [1, 4, 7]), "ពិនិត្យសាកដើម")

    @unittest.skipUnless(find_spec("numpy") is not None, "Voice dependencies are optional")
    def test_row_count_requires_context_and_acoustic_support(self):
        import numpy as np

        tokens = ("<blank>", "<unk>", "<s>", "</s>", "<pad>", "រាប់", "ជួល", "ដែលខ្វះ", "ជួរ", "នឹង", "អ្នក")
        frames = np.full((9, len(tokens)), -20.0)
        frames[:, 0] = 0.0
        frames[4, 6] = 4.0
        frames[4, 8] = 1.0
        peaks = [1, 4, 7]
        self.assertEqual(resolve_accounting_terms(frames, tokens, [5, 6, 7], peaks), "រាប់ជួរដែលខ្វះ")
        self.assertEqual(resolve_accounting_terms(frames, tokens, [9, 6, 10], peaks), "នឹងជួលអ្នក")

        frames[4, 8] = -10.0
        self.assertEqual(resolve_accounting_terms(frames, tokens, [5, 6, 7], peaks), "រាប់ជួលដែលខ្វះ")
