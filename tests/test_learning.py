import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi import HTTPException
from sampheas_ai import learning as learn
from sampheas_ai.web import PracticeTurn, practice_turn


class ReviewTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, SAMPHEAS_REVIEW_DB=str(Path(tmp.name)/"review.sqlite"),
                         SAMPHEAS_COLAB_QUEUE="",SAMPHEAS_PRACTICE_GEMMA="0")
        env.start()
        self.addCleanup(env.stop)
        self.turn = PracticeTurn(question_id="V3-DA-002",answer="ក្រុមទាំងពីរបានឯកភាពលើនិយមន័យ។",allow_follow_up=False)
        self.receipt = learn.Receipt(**practice_turn(self.turn)["review_receipt"])
        self.key = self.receipt.example["id"]
        self.share = learn.Submission(receipt=self.receipt,consent=True,rating="incorrect",
                                      issue="wrong_credit",note="Reviewer note only")
        self.approve = learn.Decision(version=1,state="approved",candidate="យើងឯកភាពគ្នា។",
                                      feedback="អ្នកបានរកនិយមន័យរួម។ តើអ្នកកត់និយមន័យនេះទុកនៅឯណា?",checked=True)

    def test_local_choice_never_uses_either_model(self):
        with patch("sampheas_ai.web.colab_grader") as remote, patch("sampheas_ai.web.configured_rubric_feedback") as gpu:
            reply = practice_turn(self.turn.model_copy(update={"feedback_mode": "rules"}))
            remote.assert_not_called()
            gpu.assert_not_called()
        self.assertEqual(reply["feedback_transport"], "local")
        self.assertEqual(reply["feedback_source"], "rules")

    def test_colab_offline_does_not_silently_switch(self):
        with self.assertRaises(HTTPException) as err:
            practice_turn(self.turn.model_copy(update={"feedback_mode": "colab"}))
        self.assertEqual(err.exception.status_code, 503)

    def test_remote_rule_fallback_preserves_route_in_review(self):
        with patch("sampheas_ai.web.colab_grader") as remote:
            remote.return_value.assess.side_effect = lambda engine,qid,answer: engine.assess(qid,answer,discussion=False)
            reply = practice_turn(self.turn.model_copy(update={"feedback_mode": "colab"}))
            remote.return_value.assess.assert_called_once()
        ex = reply["review_receipt"]["example"]
        self.assertEqual((ex["transport"], ex["grader"]), ("colab", "rules"))
        self.assertIsNone(ex["checkpoint"])

    def test_every_practice_question_can_be_rated(self):
        from sampheas_ai.feedback import load_v3_practice_engine
        engine = load_v3_practice_engine()
        for qid,question in engine.questions.items():
            with self.subTest(qid=qid):
                reply = practice_turn(PracticeTurn(question_id=qid, answer="ខ្ញុំពិនិត្យឯកសារជាមុន។",allow_follow_up=False))
                ex = reply["review_receipt"]["example"]
                self.assertEqual(ex["question_id"],qid)
                self.assertEqual(ex["feedback"],reply["feedback"])
                self.assertTrue(ex["family"])
        self.assertFalse(learn.queue()["items"])

    def test_no_save_on_turn_or_no_consent(self):
        self.assertEqual(learn.queue()["items"],[])
        with self.assertRaises(HTTPException):
            learn.submit(self.share.model_copy(update={"consent":False}))
        self.assertEqual(learn.queue()["items"],[])

    def test_unchanged_snapshot_only(self):
        self.share.receipt.example["feedback"]="different feedback"
        with self.assertRaises(HTTPException):
            learn.submit(self.share)
        self.assertFalse(learn.queue()["items"])

    def test_expiry(self):
        with patch.object(learn.time,"time",return_value=self.receipt.example['created']+86401):
            with self.assertRaises(HTTPException):
                learn.submit(self.share)

    def test_only_corrected_approved_examples_export(self):
        learn.submit(self.share)
        learn.submit(self.share)
        self.assertEqual(learn.queue()["counts"]["pending"],1)
        self.assertEqual(json.loads(learn.export().body),[])
        for bad in [{"checked":False},{"feedback":"   "},{"feedback":self.receipt.example["feedback"]}]:
            with self.assertRaises(HTTPException):
                learn.decide(self.key,self.approve.model_copy(update=bad))
        learn.decide(self.key,self.approve)
        record, = json.loads(learn.export().body)
        self.assertEqual(set(record),{"id","family","role","question","candidate","feedback","source"})
        self.assertEqual(record["feedback"],self.approve.feedback)
        self.assertEqual(record["candidate"],self.approve.candidate)
        with self.assertRaises(HTTPException):
            learn.decide(self.key,self.approve)
        learn.decide(self.key,learn.Decision(state="pending",version=2))
        self.assertEqual(json.loads(learn.export().body),[])
        learn.decide(self.key,learn.Decision(state="rejected",version=3))
        self.assertEqual(json.loads(learn.export().body),[])
        self.assertEqual(learn.queue()["counts"]["rejected"],1)

    def test_helpful_still_requires_review_and_withdrawal_excludes(self):
        self.share.rating="helpful"
        self.share.issue=""
        learn.submit(self.share)
        self.assertFalse(json.loads(learn.export().body))
        learn.decide(self.key,self.approve.model_copy(update={"feedback":self.receipt.example["feedback"]}))
        self.assertTrue(json.loads(learn.export().body))
        learn.withdraw(self.receipt)
        self.assertFalse(json.loads(learn.export().body))
        self.assertEqual(sum(learn.queue()["counts"].values()),0)

    def test_approval_deduplication(self):
        learn.submit(self.share)
        learn.decide(self.key,self.approve)
        receipt = learn.Receipt(**practice_turn(self.turn)["review_receipt"])
        learn.submit(self.share.model_copy(update={"receipt":receipt}))
        with self.assertRaises(HTTPException):
            learn.decide(receipt.example["id"],self.approve)
        self.assertEqual(len(json.loads(learn.export().body)),1)

    def test_reviewer_code_expires_and_rotates(self):
        with self.assertRaises(HTTPException):
            learn.reviewer("")
        code=learn.issue_code()
        learn.reviewer(code)
        new=learn.issue_code()
        with self.assertRaises(HTTPException):
            learn.reviewer(code)
        with patch.object(learn.time,"time",return_value=10**11):
            with self.assertRaises(HTTPException):
                learn.reviewer(new)
