import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from contextlib import closing

from sampheas_ai import web
from sampheas_ai.catalog_db import build, Catalog


class CatalogTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.path = Path(cls.temp.name) / "catalog.sqlite"
        cls.knowledge = web.load_assistant()
        cls.engine = web.load_v3_practice_engine()
        with patch.dict(os.environ, SAMPHEAS_CATALOG=""):
            cls.roles = web.assistant_roles()
            build(cls.path, cls.roles, cls.knowledge, cls.engine)
        cls.db = Catalog(cls.path)

    def test_question_and_rubric_parity(self):
        self.assertEqual(self.db.roles(), self.roles)
        self.assertEqual(self.db.questions(), list(self.engine.questions.values()))
        for key, q in self.engine.questions.items():
            e = self.db.engine(key)
            self.assertEqual(e.questions, {key: q})
            self.assertEqual(e.rules, {key: self.engine.rules[key]})
        self.assertFalse(self.db.engine("missing").questions)

    def test_chat_guide_and_ranker(self):
        self.assertEqual(self.db.assistant().references, self.knowledge.references)
        for ref in self.knowledge.references:
            role = None if ref.role_id == "all_positions" else ref.role_id
            result = self.knowledge.answer(ref.question,role)
            self.assertEqual(self.db.exact(ref.question,role).answer,result["answer"])

    def test_read_only_and_no_interview_storage(self):
        with closing(sqlite3.connect(self.db.uri,uri=True)) as conn:
            self.assertEqual({r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")},
                             {"roles","practice","guide"})
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute("CREATE TABLE forbidden(id INTEGER)")

    def test_real_request_uses_sqlite_and_does_not_log_answer(self):
        candidate="ខ្ញុំផ្ទៀងលេខវិក្កយបត្រនិងចំនួនទឹកប្រាក់។"
        with patch.dict(os.environ,SAMPHEAS_CATALOG=str(self.path)), self.assertLogs('uvicorn.error') as log:
            r=web.practice_turn(web.PracticeTurn(question_id="V3-AC-002",answer=candidate,allow_follow_up=False))
            self.assertIn("ផ្អាក",r["feedback"])
            self.assertIn("សុំការបញ្ជាក់ពីអ្នកមានសិទ្ធិ",r["feedback"])
        self.assertIn("feedback_rubric",str(log.output))
        self.assertNotIn(candidate,str(log.output))
