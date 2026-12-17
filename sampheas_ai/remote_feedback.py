"""Optional Docker client for the user-started Colab CLI worker."""
import json
import os
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4
from fastapi import HTTPException


class ColabFeedback:
    def __init__(self, queue):
        self.queue = Path(queue)
        self.checkpoint = json.loads((self.queue / 'ready.json').read_text())

    def assess(self, engine, qid, answer):
        key = self.queue / uuid4().hex
        tmp = key.with_suffix('.sending')
        job = key.with_suffix('.request')
        reply = key.with_suffix('.result')
        try:
            tmp.write_text(json.dumps(dict(question_id=qid, answer=answer)))
            tmp.replace(job)
            deadline = monotonic() + 190
            while monotonic() < deadline:
                if reply.exists():
                    data = json.loads(reply.read_text())
                    if data.get('question_id') == qid and 'feedback' in data:
                        return data
                    break
                sleep(0.1)
            raise HTTPException(status_code=503, detail="Colab feedback was unavailable. Check the launcher.")
        finally:
            for p in (tmp, job, reply):
                p.unlink(missing_ok=True)


def colab_grader():
    path = os.getenv('SAMPHEAS_COLAB_QUEUE')
    return ColabFeedback(path) if path else None
