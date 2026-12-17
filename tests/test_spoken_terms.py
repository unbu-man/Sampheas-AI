import unittest
from importlib.util import find_spec

from sampheas_ai.khmer_terms import interview_suggestion
from sampheas_ai.voice import spoken_coaching


@unittest.skipUnless(find_spec("numpy"), "Voice dependencies are optional")
class SpeechHintTests(unittest.TestCase):
    @staticmethod
    def suggest(lead, observed, candidate, tail, context, gap=0.5):
        import numpy as np
        tokens = ("", "", "", "", "", lead, observed, tail, candidate)
        scores = np.full((9, len(tokens)), -30.0)
        scores[:, 0] = 0
        scores[1, 5] = scores[4, 6] = scores[7, 7] = 9
        scores[4, 8] = 9-gap
        return interview_suggestion(scores, tokens, [5, 6, 7], [1, 4, 7], context)

    def test_title_prompt_and_acoustic_score_are_both_required(self):
        for lead, observed, target, tail in [
            ("ខ្ញុំចង់ធ្វើការជា", "ខណានេយោក", "គណនេយ្យករ", "នៅភ្នំពេញ"),
            ("ជំនួយការ", "ទិនៃ", "ទិន្នន័យ", "ស្តុក"),
        ]:
            args = (lead, observed, target, tail)
            self.assertEqual(self.suggest(*args, "career"),lead+target+tail)
            self.assertIsNone(self.suggest(*args, "behavioral"))
            self.assertIsNone(self.suggest(*args, "career", gap=19))
            self.assertIsNone(self.suggest("មិន"+lead, observed, target, tail, "career"))
            self.assertIsNone(self.suggest(lead, observed, target, tail+"ឬអ្នកគ្រប់គ្រង", "career"))

    def test_priority_is_not_automatically_agreement(self):
        self.assertIsNone(self.suggest("យើងផ្តល់", "អាទិភាព", "ឯកភាព", "ដល់អតិថិជន", "behavioral"))
        self.assertIsNone(self.suggest("ពិភាក្សាហើយ", "អាទិភាព", "ឯកភាព", "ប្រើ", "behavioral", gap=10))
        self.assertIsNone(self.suggest("មិន", "ដាក់ទង", "ដាក់ទង់", "លើលទ្ធផល", "behavioral"))

    def test_no_coaching_override_for_mistakes_or_negation(self):
        reply = dict(status="needs_correction",feedback="unchanged")
        answer="ខ្ញុំផ្តល់ជម្រើស សុំការបញ្ជាក់ពីបេក្ខជន និងកែប្រតិទិន។"
        self.assertEqual(spoken_coaching('V3-HR-002', answer, reply), 'unchanged')
        reply['status']='coaching'
        self.assertEqual(spoken_coaching('V3-HR-002', 'មិន'+answer, reply), 'unchanged')
        self.assertIn("តើអ្នកជូនដំណឹង",spoken_coaching('V3-HR-002', answer, reply))
        self.assertNotIn("តើអ្នកជូនដំណឹង",spoken_coaching('V3-HR-002', answer+"ផ្ញើពេលទៅភាគីទាំងពីរ", reply))

@unittest.skipUnless(find_spec("numpy"), "Voice dependencies are optional")
class VoiceTitleContextTests(unittest.TestCase):
    def test_preserve_introduction_and_location(self):
        from unittest.mock import patch
        from sampheas_ai import khmer_terms
        import numpy as np
        job = "ជំនួយការទិបនៃសេវាអតិថិជន"
        correct = "ជំនួយការទិន្នន័យសេវាអតិថិជន"
        tokens = ("",)*5 + ("ខ្ញុំចង់ធ្វើការជា", job, "នៅភ្នំពេញ")
        with patch.object(khmer_terms, "_short_title", return_value=correct) as compare:
            result = interview_suggestion(np.zeros((9,8)), tokens, [5,6,7], [1,4,7], 'career')
            self.assertEqual(result,tokens[5]+correct+tokens[7])
            self.assertEqual(compare.call_args.args[2:],([6],job))

    def test_district_and_service_are_valid_words_on_their_own(self):
        from sampheas_ai.khmer_terms import _short_title
        for title in ("មន្ត្រីស្រុក", "ជំនួយការទិន្នន័យស្រុក", "បុគ្គលិកសេវាអតិថិជន"):
            self.assertIsNone(_short_title(None, (), (), title))

    def test_no_agreement_credit_from_a_weak_signal(self):
        args=("ពិភាក្សា","ឯទិភាព","ឯកភាព","ប្រើប្រភេទតែមួយ")
        self.assertIsNone(SpeechHintTests.suggest(*args,"career"))
        self.assertIsNone(SpeechHintTests.suggest(*args,"behavioral",gap=14))
        self.assertEqual(SpeechHintTests.suggest(*args,"behavioral"),args[0]+args[2]+args[3])


class ComplaintEvidenceTests(unittest.TestCase):
    def assess(self,text):
        from sampheas_ai.feedback import load_v3_practice_engine
        from sampheas_ai.feedback_review import review_feedback
        engine = load_v3_practice_engine()
        question = 'V3-CSD-002'
        raw = engine.assess(question,text,discussion=False)
        return review_feedback(raw,text,engine.rules[question])

    def test_old_examples_do_not_confirm_testing_new_ones(self):
        d=self.assess("យើងពិភាក្សាហើយឯកភាពប្រើប្រភេទថ្មី រួចសាកដាក់ប្រភេទលើបណ្ដឹងចាស់ដប់ករណី។")
        self.assertEqual(d['matched_checks'],['agreement'])
        self.assertEqual(d['unconfirmed_checks'],['verify'])
        self.assertIn("បណ្ដឹងចាស់",d['feedback'])
        self.assertIn("សូមសាកល្បងលើបណ្ដឹងថ្មី",d['feedback'])
        self.assertNotIn("តើក្រុមបានឯកភាព",d['feedback'])

    def test_new_complaints_and_agreement_have_separate_evidence(self):
        for case in ('បណ្តឹងថ្មី','បណ្ដឹងថ្មី','ករណីថ្មី','សំណើថ្មី'):
            text="យើងយល់ស្របលើប្រភេទរួម ហើយសាកល្បងលើ"+case+"។"
            d=self.assess(text)
            self.assertEqual(d['matched_checks'],['agreement','verify'])
            self.assertEqual(d['unconfirmed_checks'],[])
            self.assertTrue(all(e['quote'] in text for e in d['evidence']))
            self.assertNotIn('សូមសាកល្បង',d['feedback'])

    def test_dont_reward_denials_or_just_a_case_count(self):
        for text in ["ក្រុមយើងមិនបានឯកភាពលើប្រភេទទេ ហើយមិនបានសាកល្បងលើករណីថ្មីទេ។",
                     "ខ្ញុំសាកដាក់ប្រភេទលើបណ្ដឹងដប់ករណី។"]:
            self.assertFalse(self.assess(text)['matched_checks'])

    def test_disclosure_still_takes_priority(self):
        from sampheas_ai.feedback_review import review_feedback
        d=dict(question_id='V3-CSD-002',status='needs_correction',matched_checks=[],
               feedback='Keep the warning',evidence=[],privacy_review=True)
        self.assertIs(review_feedback(d,"យើងឯកភាពប្រើប្រភេទរួម ហើយសាកល្បងលើករណីថ្មី។",{}),d)


class InventoryEvidenceTests(unittest.TestCase):
    def assess(self,text):
        from sampheas_ai.feedback import load_v3_practice_engine
        from sampheas_ai.feedback_review import review_feedback
        engine = load_v3_practice_engine()
        question = 'V3-ID-002'
        return review_feedback(engine.assess(question,text,discussion=False),text,engine.rules[question])

    def test_recount_and_approval_leave_only_the_final_check(self):
        for spelling in ("ម្ដងទៀត", "ម្តងទៀត", "ឡើងវិញ"):
            d=self.assess("យើងរាប់ទំនិញ"+spelling+" រួចសុំប្រធានអនុម័តមុនកែស្តុក។")
            self.assertEqual(d["matched_checks"],["verify","authorize"])
            self.assertEqual(d["unconfirmed_checks"],["reconcile"])
            self.assertIn("សមតុល្យថ្មី",d["feedback"])

    def test_no_approval_or_receipt_credit_from_a_recount(self):
        d=self.assess("ខ្ញុំរាប់ទំនិញឡើងវិញ ហើយកែចំនួនក្នុងប្រព័ន្ធដោយមិនបានសុំការអនុម័ត។")
        self.assertEqual(d["status"],"needs_correction")
        self.assertEqual(d["matched_checks"],["verify"])
        self.assertNotIn("verify",self.assess("ខ្ញុំមិនបានរាប់ទំនិញម្ដងទៀតទេ។")["matched_checks"])

    def test_complete_answer_is_not_asked_for_the_same_step(self):
        d=self.assess("ខ្ញុំរាប់ឡើងវិញ រួចសុំប្រធានអនុម័តមុនកែ។ ក្រោយកែខ្ញុំធៀបសមតុល្យថ្មីនឹងចំនួនពិត។")
        self.assertEqual(d["unconfirmed_checks"],[])
        self.assertNotIn("តើអ្នក",d["feedback"])


@unittest.skipUnless(find_spec("numpy"), "Voice dependencies are optional")
class BehaviorRescoringTests(unittest.TestCase):
    def test_uncertain_sounds_require_context_and_acoustic_evidence(self):
        for lead, heard, candidate, tail in [
            ("ខ្ញុំ","ឆាយ","ឆែក","ថ្ងៃក្នុងផែនការ"),
            ("លើ","ទិន្ននៃ","ទិន្នន័យ","ដូចគ្នា"),
            ("ខ្ញុំ","ផ្អាត","ផ្អាក","ការបង់លុយ"),
            ("មុនការ","ចេញផ្សែយ","ចេញផ្សាយ","សិន"),
            ("ពិនិត្យ","វិក្រោយនាបាត់ព្រ","វិក្កយបត្រ","ឃើញថាថ្លៃ")
        ]:
            with self.subTest(heard=heard):
                args=(lead,heard,candidate,tail)
                self.assertEqual(SpeechHintTests.suggest(*args,'behavioral'),lead+candidate+tail)
                self.assertIsNone(SpeechHintTests.suggest(*args,'behavioral',gap=18))
                self.assertIsNone(SpeechHintTests.suggest(*args,None))
                self.assertIsNone(SpeechHintTests.suggest('ផ្សេង',heard,candidate,'ផ្សេង','behavioral'))

    def test_agreement_and_recount_need_matching_context(self):
        for lead,heard,target,tail in [
            ("ក្រុមយើង","ឯភាព","ឯកភាព","បន្ថែមជម្រើស"),
            ("រាប់ទំនិញ","ឡើនវិញ","ឡើងវិញ","សិន")
        ]:
            args=lead,heard,target,tail
            self.assertEqual(SpeechHintTests.suggest(*args,'behavioral'),lead+target+tail)
            self.assertIsNone(SpeechHintTests.suggest('ខុស',heard,target,tail,'behavioral'))
            self.assertIsNone(SpeechHintTests.suggest(*args,'behavioral',gap=20))

    def test_recording_verbs_are_not_changed_without_a_matching_object(self):
        for lead,heard,target,tail in [
            ("ខ្ញុំ","កប់","កត់","ស្ថានភាពលើប័ណ្ណទទួល"),
            ("ខ្ញុំ","ធាប","ធៀប","ថ្ងៃជាមួយផែនការ"),
            ("រាប់","ស្តុប","ស្តុក","ម្តងទៀត"),
            ("ខ្ញុំ","ទប់","ទុក","ចម្លើយដើម"),
            ("ចម្លើយដើមហើយសរសេរ","កូល","កូដ","ថ្មី"),
            ("ឆែក","វីកាឌាបាត់","វិក្កយបត្រ","ខ្ញុំឃើញថាថ្លៃ")
        ]:
            args=lead,heard,target,tail
            self.assertEqual(SpeechHintTests.suggest(*args,'behavioral'),lead+target+tail)
            self.assertIsNone(SpeechHintTests.suggest(*args,'behavioral',gap=20))
            self.assertIsNone(SpeechHintTests.suggest(lead,heard,target,'ផ្សេង','behavioral'))
