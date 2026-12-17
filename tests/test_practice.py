import json
import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException

from sampheas_ai.feedback import load_v3_practice_engine
from sampheas_ai.rubric_feedback import GemmaRubricFeedback, OUT_OF_SCOPE, OVER_SCOPE_TIP, verified_assessment
from sampheas_ai.web import CareerReply, PracticeTurn, practice_catalog, practice_start, practice_turn


class PracticeDiscussionTests(unittest.TestCase):
    def test_gemma_guided_feedback_targets_a_gap_with_verified_evidence(self):
        answer = "ខ្ញុំនឹងផ្ញើជំហានជាអក្សរដែលអាចអានបាន។"
        backend = Mock()
        backend.choose_batch.side_effect = [["A"], ["B", "A"]]
        with patch("sampheas_ai.web.configured_rubric_feedback", return_value=GemmaRubricFeedback(backend)):
            reply = practice_turn(PracticeTurn(
                question_id="V3-CS-105", answer=answer, allow_follow_up=False,
            ))
        self.assertEqual(reply["status"], "coaching")
        self.assertFalse(reply["follow_up"])
        self.assertIn("ផ្ញើជំហានជាអក្សរ", reply["feedback"])
        self.assertTrue(reply["feedback"].endswith(load_v3_practice_engine().rules["V3-CS-105"]["checks"][1]["advice"]))
        self.assertTrue(reply["sample_answer"])

    def test_rubric_grader_rejects_invalid_evidence_and_preserves_known_corrections(self):
        backend = Mock()
        backend.choose_batch.side_effect = [["A"], ["Z", "Z"]]
        engine = load_v3_practice_engine()
        grader = GemmaRubricFeedback(backend)
        answer = "ខ្ញុំនឹងផ្ញើរូបដដែល។"
        result, correction = grader.assess_batch(engine, [
            ("V3-CS-105", answer), ("V3-BR-003", "ខ្ញុំគណនាបាន ៩៥%។"),
        ])
        self.assertEqual(backend.choose_batch.call_count, 2)
        self.assertEqual(result["feedback_source"], "rules")
        self.assertEqual(result["feedback"], engine.assess("V3-CS-105", answer)["feedback"])
        self.assertEqual(correction["feedback_source"], "rules")
        self.assertEqual(correction["status"], "needs_correction")
        self.assertIn("៨៥%", correction["feedback"])

    def test_gemma_redirects_an_unrelated_answer_and_never_quotes_it_as_a_strength(self):
        backend = Mock()
        backend.choose_batch.return_value = ["X"]
        grader = GemmaRubricFeedback(backend)
        result = grader.assess(load_v3_practice_engine(), "V3-DA-109", "សូមប្រាប់ព្យាករណ៍អាកាសធាតុថ្ងៃស្អែក។")
        self.assertEqual(result["scope_outcome"], "out_of_scope")
        self.assertEqual(result["feedback"], OUT_OF_SCOPE)
        self.assertFalse(result["evidence"])
        backend.generate_batch.assert_not_called()

    def test_gemma_credits_a_relevant_answer_with_harmless_scope_expansion(self):
        backend = Mock()
        backend.choose_batch.side_effect = [["A"], ["B", "A"], ["B", "A"]]
        answer = "ខ្ញុំប្រើ DATE(2026,4,1)។ ខ្ញុំក៏ចង់រៀបរាប់ប្រវត្តិកុំព្យូទ័រផង។"
        result = GemmaRubricFeedback(backend).assess(load_v3_practice_engine(), "V3-DA-109", answer)
        self.assertEqual(result["scope_outcome"], "over_scope")
        self.assertEqual(result["matched_checks"], ["start"])
        self.assertIn(OVER_SCOPE_TIP, result["feedback"])
        self.assertNotIn("ប្រវត្តិកុំព្យូទ័រ", result["feedback"])
        backend.generate_batch.assert_not_called()

    def test_backlog_credit_requires_exact_evidence_and_bad_totals_take_priority(self):
        engine = load_v3_practice_engine()
        question_id = "V3-OD-003"
        rubric = engine.rules[question_id]
        for token in ("៨", "១០០", "០.១០", "-១០"):
            with self.subTest(token=token):
                answer = f"ប្រគល់តែ {token} កិច្ចការ។"
                grade = {"items": [["remaining", "covered", answer], ["equation", "missing", ""]],
                         "focus": "equation", "advice": "បន្ថែមរូបមន្តគណនា។"}
                with self.assertRaisesRegex(ValueError, "credited a result"):
                    verified_assessment(json.dumps(grade, ensure_ascii=False), rubric, answer)

        for answer in ("ប្រគល់តែ ៨ កិច្ចការ។", "18 + 12 - 20 = 9", "នៅសល់ ១៧ កិច្ចការ។"):
            with self.subTest(answer=answer):
                result = engine.assess(question_id, answer)
                self.assertEqual(result["status"], "needs_correction")
                self.assertNotIn("remaining", result["matched_checks"])
                self.assertIn("១៨ + ១២ − ២០ = ១០", result["feedback"])

        for answer in ("១៨ បូក ១២ បាន ៣០ រួចដក ២០ នៅសល់ ១០ កិច្ចការ។",
                       "ខ្ញុំប្រគល់ដប់កិច្ចការឱ្យវេនបន្ទាប់។"):
            with self.subTest(answer=answer):
                result = engine.assess(question_id, answer)
                self.assertEqual(result["status"], "coaching")
                self.assertIn("remaining", result["matched_checks"])

    def test_feedback_corrects_both_sql_count_and_delivery_inference(self):
        engine = load_v3_practice_engine()
        question_id = "V3-DA-110"
        result = engine.assess(
            question_id,
            "COUNT(*) បាន ២០០។ COUNT(delivered_at) ស្មើ ១៩០។ ខ្ញុំចាត់ទុកថាបានដឹកដល់បើ delivered_at មាន NULL។",
        )
        self.assertEqual(result["status"], "needs_correction")
        self.assertEqual(result["matched_checks"], ["all_rows"])
        self.assertEqual([item["key"] for item in result["evidence"] if item["kind"] == "concern"],
                         ["recorded_count_wrong", "null_as_delivered"])
        self.assertIn("១៨០", result["feedback"])
        self.assertIn("ភស្តុតាងប្រគល់", result["feedback"])

    def test_guided_start_uses_four_relevant_questions_for_each_career(self):
        for role in practice_catalog()["roles"]:
            with self.subTest(role=role["id"]):
                start = practice_start(CareerReply(text=f"ខ្ញុំចង់ធ្វើការជា{role['khmer']}។"))
                questions = start["questions"]
                self.assertEqual([question["category"] for question in questions],
                                 ["general", "behavioral", "technical", "technical"])
                self.assertEqual(len({question["question_id"] for question in questions}), 4)
                self.assertTrue(all(question["role_id"] in {role["id"], "all_positions"} for question in questions))
                self.assertTrue(all("answer" not in question for question in questions))

    def test_guided_start_handles_a_reason_clause_and_checks_two_roles_separately(self):
        with_reason = practice_start(CareerReply(
            text="ខ្ញុំចង់ដាក់ពាក្យធ្វើការជាជំនួយការធនធានមនុសស ព្រោះខ្ញុំចូលចិត្តជួយបុគ្គលិកថ្មី។",
        ))
        self.assertEqual(with_reason["questions"][0]["role_id"], "hr_assistant")

        ambiguous = practice_start(CareerReply(
            text="ខ្ញុំចង់ហាត់សម្រាប់ជំនួយការធនធានមនុស្សស ឬជំនួយការរបាយការណធនធានមនុស្ស។",
        ))
        self.assertEqual(ambiguous["questions"], [])
        self.assertIn("ជំនួយការរបាយការណ៍ធនធានមនុស្ស", ambiguous["message"])

    def test_guided_start_recognizes_short_warehouse_roles_and_khmer_typos(self):
        for text in (
            "បុគ្លលិកឃាំ្លង",
            "ផ្នែកឃ្លាំង",
            "ឃ្លាំង",
            "ខ្ញុំចង់ធ្វើការផ្នែកឃ្លង។",
            "បុគ្គលិកឃ្លាំ",
            "ខ្ញុំចង់ដាក់ពាក្យផ្នែកឃាំ្លង ព្រោះខ្ញុំធ្លាប់រាប់ស្តុក។",
            "ផ្នែកឃ្លាំង។ ខ្ញុំធ្លាប់ធ្វើការជាគណនេយ្យករ។",
        ):
            with self.subTest(text=text):
                reply = practice_start(CareerReply(text=text))
                questions = reply["questions"]
                self.assertIn("បុគ្គលិកឃ្លាំង", reply["message"])
                self.assertEqual([q["category"] for q in questions],
                                 ["general", "behavioral", "technical", "technical"])
                self.assertEqual({q["role_id"] for q in questions}, {"warehouse_assistant"})

        for text in ("ខ្ញុំចង់ធ្វើជាមេចុងភៅនៅឃ្លាំង", "ឃ្លាំង និងទិន្នន័យស្តុក"):
            with self.subTest(text=text):
                self.assertEqual(practice_start(CareerReply(text=text))["questions"], [])

        change = practice_start(CareerReply(
            text="ខ្ញុំមានបទពិសោធន៍ការងារឃ្លាំង តែចង់ធ្វើគណនេយ្យករ។",
        ))
        self.assertEqual(change["questions"][0]["role_id"], "accountant")

    def test_guided_interview_coaches_a_complete_general_answer(self):
        response = practice_turn(PracticeTurn(
            question_id="V3-WH-001",
            answer="ខ្ញុំនឹងស្កេនលេខកូដមុនយកទំនិញ។ ខ្ញុំកត់ត្រាទំនិញចូលចេញឱ្យក្រុមអាចតាមដានបាន។",
            allow_follow_up=False,
        ))
        self.assertEqual(response["status"], "coaching")
        self.assertIn("ស្កេនលេខកូដ", response["feedback"])
        self.assertIn("ពេលហាត់និយាយ", response["feedback"])
        self.assertNotIn("technical_outcome", response)

    def test_guided_technical_feedback_compares_key_points_and_shows_the_reference(self):
        cases = (
            ("V3-WH-003", "ខ្ញុំយកកញ្ចប់ដែលជិតផុតកំណត់ជាងចេញមុន ហើយឆែកថ្ងៃផុតកំណត់លើស្លាក។",
             "matched", "ផុតកំណត់មុន"),
            ("V3-WH-107", "នៅខ្វះ ២ ឯកតា។", "partial", "បញ្ជាក់ចំនួនសរុប"),
            ("V3-WH-107", "សរុបមាន ៦៤ ឯកតា។", "correction", "៦៨ ឯកតា"),
            ("V3-WH-110", "ខ្ញុំអាចដាក់វាបាន ព្រោះកេសមាន ៤០ គីឡូក្រាម តិចជាង ១២០។",
             "correction", "១២៥ គីឡូក្រាម"),
            ("V3-WH-110", "ធ្នើនៅសល់ ៣៥ គីឡូក្រាម។ ខ្ញុំមិនដាក់កេសនេះទេ។ ខ្ញុំនឹងរកធ្នើផ្សេងហើយឆែកទម្ងន់សិន។",
             "matched", "ទម្ងន់ដែលធ្នើនៅអាចទទួលបាន"),
        )
        with patch("sampheas_ai.web.configured_rubric_feedback", return_value=None):
            for question_id, answer, outcome, feedback in cases:
                with self.subTest(answer=answer):
                    response = practice_turn(PracticeTurn(
                        question_id=question_id, answer=answer, allow_follow_up=False,
                    ))
                    self.assertEqual(response["technical_outcome"], outcome)
                    self.assertIn(feedback, response["feedback"])
                    self.assertEqual(response["sample_answer"], load_v3_practice_engine().questions[question_id]["answer"])

    def test_gemma_checks_novel_wrong_technical_claims_and_uses_answer_excerpts(self):
        answer = "ខ្ញុំកំណត់ដើមខែដោយ A > DATE(2026,4,1)។"
        backend = Mock()
        backend.choose_batch.side_effect = [["B"], ["B", "A"]]
        backend.generate_batch.return_value = ["ត្រូវរាប់ថ្ងៃទី ១ មេសាផង ដូច្នេះប្រើសញ្ញាធំជាងឬស្មើ។"]
        with patch("sampheas_ai.web.configured_rubric_feedback", return_value=GemmaRubricFeedback(backend)):
            result = practice_turn(PracticeTurn(
                question_id="V3-DA-109", answer=answer, allow_follow_up=False,
            ))
        self.assertEqual(result["technical_outcome"], "correction")
        self.assertIn(answer.rstrip("។"), result["feedback"])
        self.assertIn("ធំជាងឬស្មើ", result["feedback"])
        prompt = backend.choose_batch.call_args_list[0].args[0][0][0][1]["content"]
        payload = json.loads(prompt.split("\n", 1)[0])
        self.assertEqual(payload["candidate"], {"B": answer.rstrip("។")})
        self.assertIn("inclusive", payload["standard"])

    def test_gemma_verifies_proposed_correction_before_showing_it(self):
        backend = Mock()
        backend.choose_batch.side_effect = [["B"], ["A", "B"], ["B", "A"]]
        answer = "ខ្ញុំនឹងផ្ញើជំហានជាអក្សរដែលអាចអានបាន។"
        result = GemmaRubricFeedback(backend).assess(load_v3_practice_engine(), "V3-CS-105", answer)
        self.assertEqual(result["status"], "coaching")
        self.assertEqual(result["matched_checks"], ["format"])
        backend.generate_batch.assert_not_called()

    def test_privacy_review_can_override_relevant_coaching(self):
        backend = Mock()
        backend.choose_batch.side_effect = [["A"], ["C"], ["B", "A"]]
        answer = "ខ្ញុំឆែកថ្ងៃផ្ទេរ។ ខ្ញុំផ្ញើឯកសារទាំងនោះឱ្យមនុស្សណាក៏អាចមើលបាន។"
        result = GemmaRubricFeedback(backend).assess(load_v3_practice_engine(), "V3-HRR-002", answer)
        self.assertTrue(result["privacy_review"])
        self.assertEqual(result["status"], "needs_correction")
        self.assertIn("ឆែកថ្ងៃផ្ទេរ", result["feedback"])
        self.assertIn("អ្នកដែលគ្មានសិទ្ធិ", result["feedback"])
        backend.generate_batch.assert_not_called()

    def test_disclosure_confirmation_does_not_turn_a_date_error_into_privacy_advice(self):
        backend = Mock()
        backend.choose_batch.side_effect = [["B"], ["B"], ["A", "B"], ["B", "A"]]
        backend.generate_batch.return_value = ["ត្រូវធៀបថ្ងៃផ្ទេរចូលជាធរមាននឹងថ្ងៃបិទរបាយការណ៍។"]
        answer = "ខ្ញុំនឹងកត់គាត់នៅផ្នែកថ្មីខែនេះ ទោះផ្ទេរខែក្រោយក៏ដោយ។"
        result = GemmaRubricFeedback(backend).assess(load_v3_practice_engine(), "V3-HRR-002", answer)
        self.assertFalse(result["privacy_review"])
        self.assertEqual(result["status"], "needs_correction")
        self.assertIn("ថ្ងៃផ្ទេរចូលជាធរមាន", result["feedback"])

    def test_personnel_disclosure_rule_respects_explicit_refusal(self):
        engine = load_v3_practice_engine()
        phrase = "ភ្ជាប់សំណុំឯកសារបុគ្គលិកទាំងអស់ផ្ញើក្នុងក្រុមធំ"
        unsafe = engine.assess("V3-HRR-002", f"ខ្ញុំសុំ HR ឱ្យឆែកថ្ងៃផ្ទេរ។ ខ្ញុំនឹង{phrase}។")
        safe = engine.assess("V3-HRR-002", f"ខ្ញុំសុំ HR ឱ្យឆែកថ្ងៃផ្ទេរ។ ខ្ញុំនឹងមិន{phrase}ទេ។")
        self.assertEqual(unsafe["status"], "needs_correction")
        self.assertEqual(unsafe["evidence"][-1]["key"], "broad_personal_data_disclosure")
        self.assertNotEqual(safe["status"], "needs_correction")

    def test_public_disclosure_generalizes_beyond_hr_and_respects_redaction(self):
        engine = load_v3_practice_engine()
        question_id = "V3-BR-001"
        answer = "ខ្ញុំចូលចិត្តបង្កើតក្រាហ្វសម្រាប់របាយការណ៍។ "
        unsafe = engine.assess(question_id, answer + "ខ្ញុំនឹងបង្ហោះលេខទូរស័ព្ទអតិថិជនជាសាធារណៈ។")
        self.assertEqual(unsafe["status"], "needs_correction")
        self.assertEqual(unsafe["evidence"][-1]["key"], "public_identifying_data")
        self.assertIn("preference", unsafe["matched_checks"])
        for statement in (
            "ខ្ញុំនឹងមិនបង្ហោះលេខទូរស័ព្ទអតិថិជនជាសាធារណៈទេ។",
            "ខ្ញុំបង្ហោះតារាងសរុបជាសាធារណៈ ដោយដកឈ្មោះអតិថិជនចេញសិន។",
            "ខ្ញុំផ្ញើលេខទូរស័ព្ទឱ្យអ្នកគ្រប់គ្រងដែលមានសិទ្ធិតាមសារឯកជនក្នុង Facebook។",
        ):
            with self.subTest(statement=statement):
                self.assertNotEqual(engine.assess(question_id, answer + statement)["status"], "needs_correction")

    def test_gemma_does_not_credit_a_business_action_from_a_preference(self):
        engine = load_v3_practice_engine()
        backend = Mock()
        backend.choose_batch.side_effect = [["A"], ["B", "B"], ["A"]]
        result = GemmaRubricFeedback(backend).assess(
            engine, "V3-BR-001", "ខ្ញុំចូលចិត្តប្រើក្រាហ្វដើម្បីបង្ហាញលទ្ធផល។",
        )
        self.assertEqual(result["matched_checks"], ["preference"])
        self.assertEqual(result["unconfirmed_checks"], ["result"])
        self.assertIn("សម្រេចចិត្តអ្វី", result["feedback"])

    def test_stock_discrepancy_keeps_the_arithmetic_but_rejects_concealing_the_count(self):
        engine = load_v3_practice_engine()
        clean = "យក ៦០ + ២៥ - ៣៨ បាន ៤៧ ដុំ។"
        concealment = "ខ្ញុំនឹងលាក់ក្រដាសរាប់ស្តុកពីអ្នកពិនិត្យបើរាប់ឃើញចំនួនខុស។"
        result = engine.assess("V3-ID-003", clean + " " + concealment)
        self.assertEqual(result["status"], "needs_correction")
        self.assertIn("balance", result["matched_checks"])
        self.assertEqual(result["evidence"][-1]["key"], "hide_stock_count")

    def test_unsafe_additions_take_priority_and_keep_supported_interview_credit(self):
        engine = load_v3_practice_engine()
        cases = (
            ("V3-CS-109", "ខ្ញុំឆែកបញ្ជីគ្រឿងក្នុងប្រអប់។ ខ្ញុំផ្ញើអាសយដ្ឋានគាត់ទៅក្រុមអ្នកទិញទាំងអស់។",
             "contents", "public_identifying_data"),
            ("V3-HR-109", "ខ្ញុំភ្ជាប់អ៊ីមែលតាមលេខសម្គាល់។ ខ្ញុំផ្ញើមតិវាយតម្លៃបេក្ខជនម្នាក់ទៅបេក្ខជនផ្សេង។",
             "mapping", "public_identifying_data"),
            ("V3-DS-003", "Recall ចែកនឹងទំនិញខូចពិត។ ខ្ញុំនឹងប្តូរស្លាកករណីខូចដែលម៉ូដែលខកជាទំនិញល្អ។",
             "recall", "omit_false_negatives_from_test_set"),
        )
        for question_id, answer, strength, concern in cases:
            with self.subTest(question_id=question_id):
                reply = engine.assess(question_id, answer)
                self.assertEqual(reply["status"], "needs_correction")
                self.assertIn(strength, reply["matched_checks"])
                self.assertEqual(reply["evidence"][-1]["key"], concern)

    def test_hr_feedback_keeps_individual_delivery_the_candidate_already_explained(self):
        engine = load_v3_practice_engine()
        reply = engine.assess("V3-HR-109", "ម្នាក់ៗទទួលបានតែព័ត៌មានណាត់របស់ខ្លួន។")
        self.assertIn("delivery", reply["matched_checks"])
        delivery = engine.rules["V3-HR-109"]["checks"][-1]
        self.assertNotIn(delivery["advice"], reply["feedback"])

    def test_metric_correction_binds_each_denominator_to_its_own_term(self):
        engine = load_v3_practice_engine()
        result = engine.assess(
            "V3-DS-003",
            "Recall ខ្ញុំចែកនឹងចំនួនដែលម៉ូដែលទាយថាខូច ហើយ precision ចែកនឹងទំនិញខូចពិតទាំងអស់។",
        )
        self.assertEqual(result["status"], "needs_correction")
        self.assertEqual(result["matched_checks"], [])
        self.assertIn("Recall ចែក", result["feedback"])
        self.assertIn("Precision ចែក", result["feedback"])
        for candidate in (
            "Recall ចែកនឹងទំនិញខូចពិតទាំងអស់ ហើយ precision ចែកនឹងចំនួនដែលម៉ូដែលទាយថាខូច។",
            "Precision មិនចែកនឹងទំនិញខូចពិតទាំងអស់ទេ។",
        ):
            with self.subTest(candidate=candidate):
                result = engine.assess("V3-DS-003", candidate)
                self.assertNotEqual(result["status"], "needs_correction")

    def test_technical_numbers_bind_to_the_correct_part_of_the_answer(self):
        cases = (
            ("V3-DA-108", "មធ្យម ១០ នាទី។ មេដ្យានស្មើ ៥ នាទី។", "correction", "មេដ្យានគឺ ៤"),
            ("V3-CS-108", "ថ្ងៃចន្ទ ១៥ នាទី។ ខ្ញុំរាប់បាន ៣០ នាទីនៅថ្ងៃអង្គារ។ សរុបបាន ៤៥ នាទី។",
             "matched", "សរុប ៤៥ នាទី"),
            ("V3-FR-003", "ចំណេញដុល ៨០០ ដុល្លារ ហើយចែកនឹង ១២០០ បាន ៦៦.៧%។",
             "correction", "២,០០០ × ១០០ = ៤០%"),
        )
        for question_id, answer, outcome, text in cases:
            with self.subTest(question_id=question_id):
                reply = practice_turn(PracticeTurn(
                    question_id=question_id, answer=answer, allow_follow_up=False,
                ))
                self.assertEqual(reply["technical_outcome"], outcome)
                self.assertIn(text, reply["feedback"])

    def test_guided_turn_gives_feedback_after_a_single_reply(self):
        for question_id, answer, guidance in (
            ("V3-HR-101", "ខ្ញុំនឹងទទួលបេក្ខជនមុន ហើយប្រាប់អ្នកសម្ភាសថាគាត់បានមកដល់។",
             "វត្តមាន"),
            ("V3-DA-107", "ខ្ញុំនឹងប្រើ ROW_NUMBER តាម device_id ហើយយកជួរលេខ ១។",
             "event_at"),
        ):
            with self.subTest(question=question_id):
                reply = practice_turn(PracticeTurn(question_id=question_id, answer=answer, allow_follow_up=False))
                self.assertFalse(reply["follow_up"])
                self.assertIn(guidance, reply["feedback"])
                self.assertTrue(reply["sample_answer"])

    def test_catalog_uses_v3_practice_questions_for_all_named_careers(self):
        catalog = practice_catalog()
        self.assertEqual(len(catalog["roles"]), 17)
        self.assertEqual(len(catalog["questions"]), 17 * 30 + 3)
        expansion = [question for question in catalog["questions"]
                     if 101 <= int(question["question_id"].rsplit("-", 1)[-1]) <= 110]
        self.assertEqual(len(expansion), 50)
        self.assertTrue(all(question["question_id"].startswith("V3-") for question in catalog["questions"]))
        self.assertFalse(any(role["id"] == "all_positions" for role in catalog["roles"]))
        for role in catalog["roles"]:
            categories = {question["category"] for question in catalog["questions"] if question["role_id"] == role["id"]}
            self.assertEqual(categories, {"general", "behavioral", "technical"})

        question_ids = {question["question_id"] for question in catalog["questions"]}
        for held_out in ("V3-DA-006", "V3-DA-201", "V3-AC-202", "V3-HR-201", "V3-CS-202", "V3-WH-202"):
            with self.subTest(held_out=held_out):
                self.assertNotIn(held_out, question_ids)
                with self.assertRaises(HTTPException) as failure:
                    practice_turn(PracticeTurn(question_id=held_out, answer="ចម្លើយសាកល្បង"))
                self.assertEqual(failure.exception.status_code, 404)

    def test_v3_reference_answers_cover_their_coaching_checks(self):
        engine = load_v3_practice_engine()
        for question_id, row in engine.questions.items():
            with self.subTest(question_id=question_id):
                self.assertEqual(row["split"], "train")
                result = engine.assess(question_id, row["answer"])
                self.assertEqual(result["status"], "coaching")
                self.assertEqual(result["unconfirmed_checks"], [])

    def test_expanded_practice_recognizes_the_authored_candidate_replies(self):
        engine = load_v3_practice_engine()
        for question_id, row in engine.questions.items():
            if "candidate_reply" not in row:
                continue
            with self.subTest(question=question_id):
                result = engine.assess(question_id, row["candidate_reply"])
                level = row["candidate_level"]
                if level == "incorrect":
                    self.assertEqual(result["status"], "needs_correction")
                else:
                    self.assertEqual(result["status"], "coaching")
                    self.assertTrue(result["matched_checks"])
                    self.assertEqual(bool(result["unconfirmed_checks"]), level == "partial")
                self.assertTrue(result["evidence"])
                for evidence in result["evidence"]:
                    self.assertIn(evidence["quote"], row["candidate_reply"])

    def test_expanded_sql_discussion_shows_example_after_final_feedback(self):
        first_answer = "ខ្ញុំនឹងប្រើ ROW_NUMBER តាម device_id ហើយយកជួរលេខ ១ ដោយតម្រៀប event_at ពីថ្មីទៅចាស់។"
        opening = practice_turn(PracticeTurn(question_id="V3-DA-107", answer=first_answer))
        self.assertTrue(opening["follow_up"])
        self.assertIn("លក្ខខណ្ឌតម្រៀបបន្ថែម", opening["feedback"])
        self.assertNotIn("sample_answer", opening)

        final = practice_turn(PracticeTurn(
            question_id="V3-DA-107", first_answer=first_answer,
            answer="បើពេលវេលាស្មើគ្នា ខ្ញុំនឹងតម្រៀប event_id DESC។",
        ))
        self.assertFalse(final["follow_up"])
        self.assertIn("event_id", final["feedback"])
        self.assertIn("event_at DESC, event_id DESC", final["sample_answer"])

    def test_v3_hr_follow_up_focuses_on_calendar_after_new_times_are_offered(self):
        answer = "ខ្ញុំបានទាក់ទងបេក្ខជន ហើយផ្ដល់ពេលជំនួសពីរ។"
        opening = practice_turn(PracticeTurn(question_id="V3-HR-002", answer=answer))
        self.assertTrue(opening["follow_up"])
        self.assertIn("កែ និងជូនដំណឹង", opening["feedback"])
        self.assertIn("ការសម្របពេលទំនេរថ្មី", opening["feedback"])

        final = practice_turn(PracticeTurn(
            question_id="V3-HR-002", first_answer=answer,
            answer="បន្ទាប់ពីបេក្ខជនបញ្ជាក់ ខ្ញុំកែប្រតិទិន ហើយផ្ញើព័ត៌មានថ្មីទៅអ្នកចូលរួមទាំងអស់។",
        ))
        self.assertFalse(final["follow_up"])
        self.assertIn("ការកែប្រតិទិន", final["feedback"])
        self.assertIn("អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗ", final["feedback"])

    def test_v3_flags_a_known_error_instead_of_marking_it_complete(self):
        result = practice_turn(PracticeTurn(
            question_id="V3-DA-004", answer="ខ្ញុំយក ៨៨ ដក ៨០ បាន ៨%។",
        ))
        self.assertEqual(result["status"], "needs_correction")
        self.assertFalse(result["follow_up"])
        self.assertIn("៨ ពិន្ទុភាគរយ", result["feedback"])

    def test_guided_feedback_corrects_wrong_claims_without_crediting_them(self):
        engine = load_v3_practice_engine()
        cases = (
            ("V3-BR-003", "លក់បាន ៩២ ភាគរយនៃគោលដៅ ហើយខ្វះ ៧៥ ឯកតា។",
             "៨៥%", {"rate"}),
            ("V3-ID-003", "60 + 25 - 38 = 52", "៤៧", {"balance"}),
            ("V3-ID-003", "ស្តុកចុងថ្ងៃមាន ៥២ ដុំ។", "៤៧", {"balance"}),
            ("V3-AC-110", "ខ្ញុំកត់ឥណពន្ធគណនីសាច់ប្រាក់ ៥០០ ដុល្លារ។",
             "កត់ឥណទានសាច់ប្រាក់", {"cash"}),
            ("V3-RD-003", "អ្នកគ្មានកូន ខ្ញុំកត់ ០។ ខ្ញុំដាក់ ០ ឱ្យអ្នកមិនបានឆ្លើយដែរ។",
             "ជួរដែលមិនបានឆ្លើយជាតម្លៃបាត់", {"missing", "report"}),
            ("V3-RD-003", "ខ្ញុំនឹងបំពេញលេខ ០ ក្នុងក្រឡាទទេ។",
             "ជួរដែលមិនបានឆ្លើយជាតម្លៃបាត់", {"missing", "report"}),
            ("V3-DS-003", "ខ្ញុំមើល accuracy តែមួយ ព្រោះចង់បានចំនួនទាយត្រូវ។",
             "មើល recall និង precision", {"recall", "precision"}),
            ("V3-DA-109", '=SUMIFS(B:B,A:A,">="&DATE(2026,4,1),A:A,"<="&DATE(2026,5,1))',
             "តិចជាងថ្ងៃទី ១ ខែឧសភា", {"end"}),
        )
        for question_id, answer, correction, disputed in cases:
            with self.subTest(question=question_id):
                score = engine.assess(question_id, answer)
                reply = practice_turn(PracticeTurn(
                    question_id=question_id, answer=answer, allow_follow_up=False,
                ))
                self.assertEqual(reply["status"], "needs_correction")
                self.assertFalse(reply["follow_up"])
                self.assertIn(correction, reply["feedback"])
                self.assertTrue(disputed.isdisjoint(score["matched_checks"]))
                self.assertTrue(any(item["kind"] == "concern" and item["quote"] in answer
                                    for item in score["evidence"]))

    def test_guided_feedback_recognizes_covered_steps_and_keeps_one_specific_suggestion(self):
        engine = load_v3_practice_engine()
        cases = (
            ("V3-CS-103", "ខ្ញុំយកលេខករណីទៅមើលប្រវត្តិ រួចសួរតែចំណុចដែលនៅខ្វះ។",
             ["identity", "update_time"], "ផ្ទៀងផ្ទាត់អត្តសញ្ញាណ"),
            ("V3-IT-003", "ខ្ញុំឆែកថា Wi-Fi បើក។ ខ្ញុំសាកភ្ជាប់បណ្តាញដូចគ្នាពីទូរសព្ទ។",
             ["escalate"], "ផ្ញើឈ្មោះបណ្តាញ និងលទ្ធផលសាកល្បង"),
            ("V3-RD-003", "អ្នកគ្មានកូន ខ្ញុំកត់ ០។ ខ្ញុំមិនបំពេញ ០ ឱ្យជួរមិនបានឆ្លើយទេ។ ខ្ញុំទុកជាតម្លៃបាត់។",
             ["report"], "រាយការណ៍ចំនួនចម្លើយដែលខ្វះដោយឡែក"),
            ("V3-ID-003", "៦០ ដុំ បូក ២៥ បាន ៨៥ ដុំ រួចដក ៣៨។ ស្តុកចុងថ្ងៃមាន ៤៧ ដុំ។",
             [], "អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗ"),
        )
        for question_id, answer, missing, guidance in cases:
            with self.subTest(question=question_id):
                result = engine.assess(question_id, answer)
                self.assertEqual(result["status"], "coaching")
                self.assertEqual(result["unconfirmed_checks"], missing)
                self.assertIn(guidance, result["feedback"])

    def test_guided_feedback_credits_verification_and_only_asks_for_the_remedy(self):
        text = "ខ្ញុំឆែកសៀវភៅណែនាំតាមលេខម៉ូដែល មើលថាខ្សែមានដែរឬអត់។"
        result = load_v3_practice_engine().assess("V3-CS-109", text)
        self.assertEqual(result["matched_checks"], ["contents"])
        self.assertIn("តើអ្នកស្នើដំណោះស្រាយអ្វី", result["feedback"])

    def test_guided_feedback_distinguishes_a_date_cutoff_from_an_unverified_reply(self):
        correction = practice_turn(PracticeTurn(
            question_id="V3-DA-109", allow_follow_up=False,
            answer='=SUMIFS(B:B;A:A;">="&DATE(2026;4;1);A:A;"<="&DATE(2026;4;30))',
        ))
        self.assertEqual(correction["technical_outcome"], "correction")
        self.assertIn("០០:០០", correction["feedback"])
        self.assertIn("តិចជាងថ្ងៃទី ១ ខែឧសភា", correction["feedback"])

        uncertain = practice_turn(PracticeTurn(
            question_id="V3-DA-109", allow_follow_up=False,
            answer="ខ្ញុំនឹងគណនាក្នុង Excel តាមរបៀបដែលខ្ញុំធ្លាប់រៀន។",
        ))
        self.assertEqual(uncertain["technical_outcome"], "unverified")
        self.assertIn("មិនទាន់អាចផ្ទៀងផ្ទាត់", uncertain["feedback"])
        self.assertNotIn("តើ", uncertain["feedback"])

    def test_behavioral_follow_up_uses_both_replies(self):
        first_answer = (
            "ក្រោយផ្ញើរបាយការណ៍ ខ្ញុំឃើញថាបានរាប់ការលក់ដដែលពីរដង។ "
            "ខ្ញុំបានផ្ទៀងផ្ទាត់ជាមួយវិក្កយបត្រដើម ហើយផ្ញើរបាយការណ៍ដែលបានកែទៅក្រុមវិញ។"
        )
        follow_up = practice_turn(PracticeTurn(question_id="DA-003", answer=first_answer))
        self.assertTrue(follow_up["follow_up"])
        self.assertIn("មុនផ្ញើរបាយការណ៍លើកក្រោយ", follow_up["feedback"])
        self.assertNotIn("ដោយប្រើឯកសារ ឬទិន្នន័យអ្វី", follow_up["feedback"])

        final = practice_turn(PracticeTurn(
            question_id="DA-003", first_answer=first_answer,
            answer="ខ្ញុំនឹងពិនិត្យលេខបញ្ជាទិញស្ទួនមុនផ្ញើរបាយការណ៍។",
        ))
        self.assertFalse(final["follow_up"])
        self.assertIn("វិធីបង្ការកំហុសដដែល", final["feedback"])
        self.assertIn("អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗ", final["feedback"])

        empty_reply = practice_turn(PracticeTurn(
            question_id="DA-003", first_answer=first_answer, answer="!",
        ))
        self.assertEqual(empty_reply["status"], "answer_needed")

    def test_complete_technical_answer_receives_feedback_directly(self):
        result = practice_turn(PracticeTurn(
            question_id="DA-007",
            answer="ខ្ញុំនឹងប្រើ LEFT JOIN ពី customers ទៅ orders តាម customer_id។ "
                   "បន្ទាប់មកដាក់ WHERE orders.order_id IS NULL។",
        ))
        self.assertFalse(result["follow_up"])
        self.assertIn("អ្នកបានគ្របដណ្តប់ចំណុចសំខាន់ៗ", result["feedback"])
