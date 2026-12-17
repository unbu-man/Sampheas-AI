"""Executed in the private Colab CLI kernel, after dependency setup."""
import os, sys, zipfile, hashlib, json, subprocess
from pathlib import Path

def load_interviewer():
    assert subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip()=='Tesla T4'
    src=Path('/content/sampheas_app')
    with zipfile.ZipFile('/content/sampheas_app.zip') as z:
        z.extractall(src)
    sys.path.insert(0,str(src))
    from deploy.model import MODEL_REVISION, MODEL_ID
    from deploy.adapter import activate, ADAPTER_SHA256
    from sampheas_ai.feedback import load_v3_practice_engine
    from sampheas_ai.chat_model import configured_generator
    from sampheas_ai.rubric_feedback import GemmaRubricFeedback

    snapshot=Path('/content/sampheas170/snapshot.txt').read_text().strip()
    assert Path(snapshot).name==MODEL_REVISION
    os.environ['SAMPHEAS_CHAT_MODEL_PATH']=snapshot
    generator=configured_generator()
    grader=GemmaRubricFeedback(generator.backend)
    activate(generator,grader,src/'adapter')
    engine=load_v3_practice_engine()
    return engine, grader, {'model':MODEL_ID,'revision':MODEL_REVISION,'adapter_sha256':ADAPTER_SHA256,'device':'Colab Tesla T4'}

interview_engine, interview_grader, interview_checkpoint = load_interviewer()
print('SAMPHEAS_READY='+json.dumps(interview_checkpoint))
