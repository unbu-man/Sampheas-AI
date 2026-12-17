"""Embedded interview catalog. Only curated material is persisted."""
from contextlib import closing
from dataclasses import asdict
from functools import lru_cache
import json
import logging
import os
from pathlib import Path
import sqlite3
from time import perf_counter

from sampheas_ai.assistant import Reference, canonical
from sampheas_ai.feedback import FeedbackEngine

LOG = logging.getLogger("uvicorn.error")


def build(path, roles, assistant, engine):
    """Create an immutable snapshot from validated training questions and guide."""
    def dump(item):
        return json.dumps(item, ensure_ascii=False)

    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE roles (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE guide (id TEXT PRIMARY KEY, role TEXT NOT NULL,
                                question_key TEXT, id_key TEXT, data TEXT NOT NULL);
            CREATE INDEX guide_question ON guide(question_key);
            CREATE INDEX guide_id ON guide(id_key);
            CREATE TABLE practice (id TEXT PRIMARY KEY, role TEXT NOT NULL,
                                   question TEXT NOT NULL, rubric TEXT NOT NULL);
            CREATE INDEX practice_role ON practice(role);
        """)
        db.executemany("INSERT INTO roles VALUES (?,?)", [(r["id"], dump(r)) for r in roles])
        db.executemany("INSERT INTO guide VALUES (?,?,?,?,?)", [
            (r.id, r.role_id, canonical(r.question), canonical(r.id), dump(asdict(r)))
            for r in assistant.references])
        db.executemany("INSERT INTO practice VALUES (?,?,?,?)", [
            (qid, q["role_id"], dump(q), dump(engine.rules[qid]))
            for qid, q in engine.questions.items()])
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Interview catalog failed integrity check")


class Catalog:
    def __init__(self, path):
        self.uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro&immutable=1"

    def query(self, action, sql, params=()):
        start = perf_counter()
        with closing(sqlite3.connect(self.uri, uri=True)) as db:
            rows = db.execute(sql, params).fetchall()
        if action:
            LOG.info("db=sqlite action=%s rows=%d duration_ms=%.2f",
                     action, len(rows), (perf_counter() - start) * 1000)
        return rows

    def counts(self):
        n, q, g = self.query(None, """SELECT (SELECT count(*) FROM roles),
                (SELECT count(*) FROM practice), (SELECT count(*) FROM guide)""")[0]
        return {"storage": "sqlite", "roles": n, "questions": q, "guide": g}

    def roles(self):
        return [json.loads(data) for data, in self.query("career_list", "SELECT data FROM roles ORDER BY rowid")]

    def questions(self, role=None):
        sql = "SELECT question FROM practice"
        if role is None:
            rows = self.query(None, sql + " ORDER BY rowid")
        else:
            rows = self.query("interview_questions", sql + " WHERE role IN (?, 'all_positions') ORDER BY rowid", (role,))
        return [json.loads(q) for q, in rows]

    def engine(self, qid):
        rows = self.query("feedback_rubric", "SELECT question,rubric FROM practice WHERE id=?", (qid,))
        if not rows:
            return FeedbackEngine({}, {})
        q, rule = rows[0]
        return FeedbackEngine({qid: json.loads(q)}, {qid: json.loads(rule)})

    def exact(self, question, role):
        key = canonical(question)
        rows = self.query("chat_exact", """SELECT data FROM guide
                WHERE (question_key=? OR id_key=?) AND (? IS NULL OR role IN (?, 'all_positions'))
                ORDER BY rowid LIMIT 1""", (key, key, role, role))
        return Reference(**json.loads(rows[0][0])) if rows else None

    @lru_cache(maxsize=1)
    def assistant(self):
        from sampheas_ai.assistant import make_assistant
        rows = self.query("build_chat_index", "SELECT data FROM guide ORDER BY rowid")
        return make_assistant(Reference(**json.loads(row)) for row, in rows)


def configured_catalog():
    path = os.getenv("SAMPHEAS_CATALOG")
    return _open_catalog(path) if path else None


@lru_cache(maxsize=1)
def _open_catalog(path):
    return Catalog(path)


if __name__ == "__main__":
    import sys
    from sampheas_ai.web import assistant_roles, load_assistant, load_v3_practice_engine
    if os.getenv("SAMPHEAS_CATALOG"):
        raise RuntimeError("Build from source with SAMPHEAS_CATALOG unset")
    build(sys.argv[1], assistant_roles(), load_assistant(), load_v3_practice_engine())
    print(Catalog(sys.argv[1]).counts())
