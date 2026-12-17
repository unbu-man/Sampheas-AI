import unittest

from sampheas_ai.behavioral_review import ACTIONS
from sampheas_ai.feedback_review import review_feedback
from sampheas_ai.feedback import load_v3_practice_engine


class BehavioralReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = load_v3_practice_engine()

    def assess(self, code, text):
        qid = 'V3-' + code + '-002'
        rubric = self.bank.rules[qid]
        self.assertEqual(set(ACTIONS[qid[3:]]), {step['id'] for step in rubric['checks']})
        result = review_feedback(self.bank.assess(qid, text, discussion=False), text, rubric)
        for proof in result['evidence']:
            if proof['kind'] == 'recognized_detail':
                self.assertIn(proof['quote'], text)
        return result

    def test_report_version_and_resend_are_separate(self):
        r = self.assess('BR', 'ខ្ញុំសម្គាល់ថាខ្វះសាខាមួយ ហើយកែរបាយការណ៍ពេលបានលេខ។')
        self.assertEqual(r['matched_checks'], ['provisional'])
        self.assertIn('អ្នកទទួលដើម', r['feedback'])
        self.assertNotIn('តើអ្នកសម្គាល់', r['feedback'])

    def test_budget_analysis_without_plan(self):
        r = self.assess('FR','បញ្ជីចំណាយបង្ហាញថាថ្លៃទឹកកើនឡើង។ ខ្ញុំឆែកវិក្កយបត្រ។')
        self.assertEqual(r['unconfirmed_checks'], ['future'])

    def test_schedule_partial(self):
        r = self.assess('HR','ខ្ញុំសួរពេលទំនេរ ហើយកែប្រតិទិន។')
        self.assertIn('ជូនដំណឹង', r['feedback'])
        self.assertNotIn('តើអ្នកកែ',r['feedback'])
        self.assertNotIn('confirm',r['matched_checks'])

    def test_comparison_does_not_imply_a_decision(self):
        r = self.assess('DS','ខ្ញុំសាកលើទិន្នន័យដូចគ្នា ហើយរកឃើញថាវិធីសាមញ្ញលឿនជាង។')
        self.assertEqual(r['matched_checks'], ['comparison'])
        self.assertIn('សម្រេចប្រើវិធីណា',r['feedback'])

    def test_reported_to_manager_is_not_a_receipt_entry(self):
        r = self.assess('WH','យើងដាក់កេសដាច់ដោយឡែក រួចប្រាប់ប្រធាន។')
        self.assertNotIn('report',r['matched_checks'])
        self.assertIn('ប័ណ្ណទទួល',r['feedback'])
        self.assertNotIn('ប្រាប់អ្នកណា',r['feedback'])
        r = self.assess('WH','យើងដាក់កេសដាច់ដោយឡែក រួចកត់លើប័ណ្ណទទួល។')
        self.assertIn('ប្រាប់អ្នកណា',r['feedback'])
        self.assertNotIn('តើអ្នកកត់',r['feedback'])

    def test_dont_reward_future_or_negated_actions(self):
        for prefix in ('មិនទាន់បាន', 'អត់បាន', 'មិនបាន', 'ពុំបាន', 'នឹង'):
            r = self.assess('DM', 'ខ្ញុំផ្ទៀននឹងផែនការរួច។ ខ្ញុំ'+prefix+'កែសារទេ។')
            self.assertEqual(r['matched_checks'],['verify'])
            self.assertNotIn('តើអ្នកផ្ទៀង', r['feedback'])

    def test_correction_and_scope_have_priority(self):
        for code in ACTIONS:
            for status,scope in [('needs_correction','material_error'),('needs_detail','out_of_scope'),('needs_detail','over_scope')]:
                qid='V3-'+code
                raw=dict(question_id=qid,status=status,scope_outcome=scope,
                         evidence=[],matched_checks=[],unconfirmed_checks=[],feedback='unchanged')
                self.assertIs(review_feedback(raw,'ខ្ញុំប្រាប់ប្រធាន។',self.bank.rules[qid]),raw)

    def test_accepted_and_denied_verbs_remain_distinct(self):
        d=self.assess('WH','ខ្ញុំញែកកេសចេញពីគ្នា ហើយកត់លើប័ណ្ណទទួល។ ខ្ញុំមិនទាន់បានប្រាប់ប្រធានទេ។')
        self.assertEqual(d['matched_checks'], ['isolate'])
        self.assertIn('ប្រាប់អ្នកណា', d['feedback'])
        for proof in d['evidence']:
            self.assertNotIn('ប្រាប់ប្រធាន',proof['quote'])

    def test_update_and_notification_both_missing(self):
        d=self.assess('BR','ខ្ញុំបានសរសេរថាខ្វះទិន្នន័យក្នុងរបាយការណ៍។')
        self.assertIn('កែរបាយការណ៍', d['feedback'])
        self.assertIn('អ្នកទទួលដើម',d['feedback'])

    def test_stated_outcome_is_not_an_approval(self):
        d=self.assess('DS','ខ្ញុំប្រៀបធៀបលើទិន្នន័យដូចគ្នា។ យើងមិនទាន់សម្រេចប្រើវិធីថ្មីទេ។')
        self.assertEqual(d['unconfirmed_checks'],['decision'])

    def test_unclear_data_source_does_not_erase_comparison(self):
        result=self.assess('DS','ខ្ញុំប្រៀបធៀបវិធីទាំងពីរលើឯកសារមួយ។')
        self.assertNotIn('comparison',result['matched_checks'])
        self.assertIn('ប្រៀបធៀបវិធីទាំងពីរ',result['feedback'])
        self.assertIn('រង្វាស់',result['feedback'])

    def test_denied_link_trial_is_not_a_positive_click(self):
        for verb in ('សាកចុច','សាក់ចុច','សាកល្បងចុច','បើកតំណ'):
            qid='V3-MD-002'
            answer='ខ្ញុំផ្ទៀងប្រភព។ ខ្ញុំមិនទាន់បាន'+verb+'ម្ដងទៀតទេ។'
            d=review_feedback(self.bank.assess(qid,answer,discussion=False),answer,self.bank.rules[qid])
            self.assertNotIn('test_link',d['matched_checks'])
            self.assertIn('សាកចុចតំណដែលកែរួច',d['feedback'])

    def test_showing_damage_to_the_supervisor_counts_as_reporting(self):
        d=self.assess("WH","ខ្ញុំដាក់កេសដាច់ដោយឡែក កត់លើប័ណ្ណទទួល ហើយបង្ហាញរូបថតឱ្យប្រធាន។")
        self.assertEqual(d['unconfirmed_checks'],[])
