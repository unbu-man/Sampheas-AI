"""Opt-in, temporary Mac Docker + Colab T4 mock interview. No public server."""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from uuid import uuid4
import zipfile

from deploy.adapter import ADAPTER_SHA256
from deploy.model import MODEL_REVISION

ROOT = Path(__file__).resolve().parents[1]


def bundle(dest):
    # Only the app's content and interview adapter. Never send notebooks or user files.
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for pattern in ("sampheas_ai/*.py", "sampheas_ai/voice_*.psv", "sampheas_ai/feedback_rules*.json", "sampheas_ai/knowledge/*.md",
                        "output/sampheas_dataset_v[23]/interview_questions.csv",
                        "output/sampheas_dataset_v3_expansion/practice/*.md", "deploy/adapter.py", "deploy/model.py"):
            for p in sorted(ROOT.glob(pattern)):
                z.write(p, p.relative_to(ROOT))
        for f in ("adapter_config.json", "adapter_model.safetensors"):
            z.write(ROOT/"output/gemma_round2/gemma-feedback-adapter"/f, "adapter/"+f)


def kernel(session, path, marker, timeout=600):
    proc = subprocess.run(["colab", "exec", "--session", session, "--file", str(path),
                           "--timeout", str(timeout)], text=True, capture_output=True, timeout=timeout+30)
    if proc.returncode or marker not in proc.stdout:
        raise RuntimeError("Colab did not confirm "+marker+" Check T4 availability and the CLI session.")
    return proc.stdout.rsplit(marker,1)[1].splitlines()[0].strip()


def submit(session, work, request):
    # The answer is JSON data, never interpolated as executable Python.
    encoded = base64.b64encode(json.dumps(request).encode()).decode()
    path = work/"assess.py"
    path.write_text("""import base64, json
def run_interview_request(encoded):
    data=json.loads(base64.b64decode(encoded))
    result=interview_grader.assess(interview_engine,data['question_id'],data['answer'])
    return base64.b64encode(json.dumps(result,ensure_ascii=False).encode()).decode()
print('SAMPHEAS_RESULT='+run_interview_request(""" + repr(encoded) + "))\n")
    try:
        token = kernel(session, path, "SAMPHEAS_RESULT=", 150)
        result = json.loads(base64.b64decode(token))
        if result["question_id"] != request["question_id"]:
            raise RuntimeError("Mismatched Colab result")
        return result
    finally:
        path.unlink(missing_ok=True)


def serve(session, work, info, single_test=False):
    queue = work/"queue"
    queue.mkdir(mode=0o700)
    (queue/"ready.json").write_text(json.dumps(info))
    online = queue/"online"
    online.touch()
    env = dict(os.environ, SAMPHEAS_QUEUE=str(queue), SAMPHEAS_PORT="8766")
    cmd = ["docker","compose","-p","sampheas-colab","-f","compose.yaml","-f","compose.colab.yaml"]
    def compose(*args, check=True):
        return subprocess.run(cmd+list(args), cwd=ROOT, env=env, check=check)
    try:
        compose("up","--build","-d","--wait")
        print("Docker + Colab T4 ready at http://127.0.0.1:8766 · guided answers go to Colab. Ctrl-C stops both.",flush=True)
        probe = None
        if single_test:
            probe = subprocess.Popen(cmd+["exec","-T","web","python","-m","deploy.check_model"],cwd=ROOT,env=env)
        last = time.monotonic()
        next_check = last + 45
        while time.monotonic()-last < (240 if single_test else 900):
            if probe and probe.poll() is not None:
                if probe.returncode:
                    raise RuntimeError("Docker checkpoint probe failed")
                return
            for f in queue.glob("*.request"):
                data = json.loads(f.read_text())
                f.unlink()
                try:
                    result = submit(session,work,data)
                    online.touch()
                except Exception as exc:
                    online.unlink(missing_ok=True)
                    print("Colab feedback failed",type(exc).__name__,flush=True)
                    result = {"error":"No confirmed Colab response"}
                temp = f.with_suffix(".writing")
                temp.write_text(json.dumps(result))
                temp.replace(f.with_suffix(".result"))
                last = time.monotonic()
                next_check = last + 45
            # Check allocation without sending an answer or extending the idle timer.
            if time.monotonic() >= next_check:
                try:
                    status = subprocess.run(["colab", "sessions"], capture_output=True, text=True, timeout=10)
                    if status.returncode == 0 and f"[{session}]" in status.stdout + status.stderr:
                        online.touch()
                    else:
                        online.unlink(missing_ok=True)
                except (OSError, subprocess.TimeoutExpired):
                    online.unlink(missing_ok=True)
                next_check = time.monotonic() + 45
            time.sleep(0.15)
        if single_test:
            raise RuntimeError("No successful checkpoint test")
    finally:
        compose("down", check=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test',action='store_true',help='Run one synthetic interview and stop.')
    args=parser.parse_args()
    session = "sampheas-live-"+uuid4().hex[:8]
    print("Guided answers in this optional demo are processed on your Colab T4. Use synthetic examples.",flush=True)
    with tempfile.TemporaryDirectory() as t:
        work=Path(t)
        pack=work/"catalog.zip"
        bundle(pack)
        subprocess.run(["colab","new","--session",session,"--gpu","T4"],check=True)
        try:
            subprocess.run(["colab","exec","--session",session,"--file",str(ROOT/"deploy/colab_setup.py"),"--timeout","800"],check=True)
            subprocess.run(["colab","upload","--session",session,str(pack),"/content/sampheas_app.zip"],check=True)
            info=json.loads(kernel(session,ROOT/"deploy/colab_load.py","SAMPHEAS_READY="))
            if info["adapter_sha256"]!=ADAPTER_SHA256 or info["revision"]!=MODEL_REVISION:
                raise RuntimeError("Unexpected model")
            serve(session,work,info,args.self_test)
        finally:
            subprocess.run(["colab","stop","--session",session],check=True)


if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped.")
