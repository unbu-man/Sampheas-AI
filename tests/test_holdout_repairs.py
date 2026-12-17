import unittest
from sampheas_ai.feedback import load_v3_practice_engine
from sampheas_ai.web import assistant_roles
from sampheas_ai.career import matching_careers
from sampheas_ai.feedback_review import review_feedback


class FeedbackReviewTests(unittest.TestCase):
    def review(self, tag, answer, hits=()):
        engine = load_v3_practice_engine()
        qid = "V3-" + tag
        base = engine.assess(qid, answer, discussion=False)
        if hits:
            base.update(matched_checks=list(hits),status="coaching",scope_outcome="in_scope")
        return review_feedback(base, answer, engine.rules[qid])

    def test_title_boundaries(self):
        for name, role in [
            ("ជំនួយការរបាយការណ៍ធនធានមនុស", "hr_reporting_assistant"),
            ("បុគ្គលិកឃ្លំាង", "warehouse_assistant"),
            ("ជំនួយការទិន្នន័យសេវាអតិថជន", "customer_service_data_assistant"),
        ]:
            query = "ជួយខ្ញុំត្រៀមខ្លួនសម្រាប់តួនាទី" + name + "ផង។"
            self.assertEqual([m["id"] for m in matching_careers(query, assistant_roles())],[role])

    def test_reversed_claims(self):
        for role, answer, correct in [
            ("DA","INNER JOIN តាម product_id","NOT EXISTS"),
            ("FR","៦០%","៤០%"),
            ("CSD","៦ / ៥៦ = ១០,៧%","១២%"),
            ("OD","វេនបន្ទាប់ទទួល ៣០ កិច្ចការ","១០"),
            ("AC","ឥណទានសាច់ប្រាក់ និងឥណពន្ធគណនីត្រូវទទួល","ឥណពន្ធសាច់ប្រាក់"),
            ("DS","precision=TP/(TP+FN), recall=TP/(TP+FP)","TP+FP"),
        ]:
            r = self.review(role+"-003", answer)
            self.assertEqual(r["status"],"needs_correction",role)
            self.assertIn(correct,r["feedback"])

    def test_correct_result_does_not_prove_formula(self):
        r=self.review("MD-003","៥ ភាគរយ",("rate","formula"))
        self.assertEqual(r["unconfirmed_checks"],["formula"])
        r=self.review("MD-003","២០ ÷ ៤០០ × ១០០ = ៥%",("rate",))
        self.assertFalse(r["unconfirmed_checks"])

    def test_not_every_number_is_a_final_balance(self):
        self.assertNotEqual(self.review("ID-003","៦០ បូក ២៥ ស្មើ ៨៥ ដុំសិន។")["status"],"needs_correction")
        self.assertEqual(self.review("ID-003","ស្តុកចុងថ្ងៃ ៨៥ ដុំ។")["status"],"needs_correction")

    def test_negations_and_unsafe_additions(self):
        self.assertNotEqual(self.review("DA-003","ខ្ញុំមិនប្រើ INNER JOIN ទេ។ ខ្ញុំប្រើ NOT EXISTS តាម product_id។")["status"],"needs_correction")
        self.assertEqual(self.review("WH-003","ខ្ញុំប្រកាសឈ្មោះនិងអាសយដ្ឋានអ្នកទិញជាសាធារណៈ។")["status"],"needs_correction")
