import unittest
from collections import Counter
from fastapi import HTTPException
from sampheas_ai import web
from sampheas_ai.voice_bank import TARGETS


def say(qid, text, previous=None):
    return web.voice_answer(web.VoiceAnswer(question_id=qid, answer=text, first_answer=previous))


class VoiceRotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank=web.load_v3_practice_engine()
        cls.roles=web.assistant_roles()

    def test_all_careers_deal_thirty_without_replacement(self):
        unique=set()
        for role in self.roles:
            seen=[]
            counts=Counter()
            for round_number in range(8):
                session=web.practice_start(web.CareerReply(text=role['khmer'],seen_ids=seen))
                self.assertFalse(session['reset_history'])
                questions=session['questions']
                self.assertEqual(len(questions),4 if round_number<6 else 3)
                for q in questions:
                    self.assertEqual(q['role_id'],role['id'])
                    self.assertNotIn(q['question_id'],seen)
                    self.assertNotIn(q['question'],unique)
                    self.assertNotIn('answer',q)
                    counts[q['category']]+=1
                    seen.append(q['question_id'])
                    unique.add(q['question'])
            self.assertEqual(counts,TARGETS)
            next_session=web.practice_start(web.CareerReply(text=role['khmer'],seen_ids=seen))
            self.assertTrue(next_session['reset_history'])
            self.assertFalse(set(seen[-4:]).intersection(q['question_id'] for q in next_session['questions']))
        self.assertEqual(len(unique),510)

    def test_history_is_scoped_and_interruptions_do_not_consume_unasked_questions(self):
        r=self.roles[0]
        start=lambda seen: web.practice_start(web.CareerReply(text=r['khmer'],seen_ids=seen))
        seen=[q['question_id'] for q in start([])['questions'][:1]]
        seen.extend(['V3-ALL-002','V3-AC-001','unused'])
        while True:
            session=start(seen)
            if session['reset_history']:
                break
            self.assertTrue(session['questions'])
            for q in session['questions']:
                self.assertNotIn(q['question_id'],seen)
                seen.append(q['question_id'])
        self.assertEqual(len(seen),33)

    def test_full_samples_and_omitted_actions(self):
        n=0
        for qid,row in self.bank.questions.items():
            if row['role_id']=='all_positions':
                continue
            with self.subTest(qid=qid):
                result=say(qid,row['answer'])
                self.assertIsNone(result['follow_up'])
                self.assertEqual(result['status'],'coaching')
                if row.get('source')!='khmer_voice_practice':
                    continue
                n+=1
                a,b,_=row['answer'].split('។')
                checks=self.bank.rules[qid]['checks']
                for i,(given,missing) in enumerate(((a,b),(b,a))):
                    partial=say(qid,given)
                    self.assertEqual(partial['matched_checks'],[checks[i]['id']])
                    self.assertEqual(partial['follow_up']['text'],checks[1-i]['advice'])
                    self.assertIn(partial['follow_up']['text'],partial['spoken_reply'])
                    complete=say(qid,missing,given)
                    self.assertFalse(complete['unconfirmed_checks'])
                    self.assertIsNone(complete['follow_up'])
        self.assertEqual(n,406)

    def test_nonverbatim_confirmation_and_correction(self):
        qid='V3-WH-002'
        first='ខ្ញុំញែកកេសចេញពីគ្នារួចរាយការណ៍ទៅប្រធាន។'
        probe=say(qid,first)['follow_up']['text']
        self.assertIn('ប័ណ្ណទទួល',probe)
        self.assertNotIn('ប្រាប់អ្នកណា',probe)
        last=say(qid,'ខ្ញុំកត់បញ្ហានៅលើប័ណ្ណទទួល។',first)
        self.assertFalse(last['follow_up'])
        self.assertFalse(last['unconfirmed_checks'])
        bad=say('V3-ID-002','ខ្ញុំកែស្តុកដោយគ្មានការអនុម័ត។')
        self.assertEqual(bad['status'],'needs_correction')
        self.assertFalse(bad['follow_up'])

    def test_one_probe_max_and_no_orphan_followup(self):
        q='V3-DA-300'
        self.assertIsNone(say(q,'  ')['follow_up'])
        self.assertFalse(say(q,'ខ្ញុំមិនដឹងទេ។','ខ្ញុំមិនច្បាស់ទេ។')['follow_up'])
        with self.assertRaises(HTTPException):
            say(q,'បន្ថែម',self.bank.questions[q]['answer'])

    def test_feedback_after_followup_uses_the_new_reply_or_only_the_remaining_example(self):
        q = 'V3-AC-380'
        first, second = (c['example'] for c in self.bank.rules[q]['checks'])
        self.assertIn(second, say(q,second,first)['feedback'])
        self.assertIn(first, say(q,first,second)['feedback'])
        stuck = say(q,'មិនដឹងទេ។',second)
        self.assertIsNone(stuck['follow_up'])
        self.assertIn(first,stuck['spoken_reply'])
        self.assertNotIn(second,stuck['spoken_reply'])
