"""Sampheas-AI command line. No third-party host Python packages required."""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from urllib.request import Request, urlopen
import zipfile

from deploy.adapter import ADAPTER_SHA256
from deploy.model import MODEL_ID, MODEL_REVISION

ROOT = Path(__file__).resolve().parent
TRAIN = ROOT / 'output/gemma_round2'
TEST = ROOT / 'output/holdout170'
LOCAL = ['docker', 'compose', '-f', str(ROOT/'compose.yaml')]
PORT = int(os.getenv('SAMPHEAS_PORT', '8765'))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def run(*cmd, **kwargs):
    subprocess.run(cmd, cwd=ROOT, check=True, **kwargs)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_model():
    folder = TRAIN/'gemma-feedback-adapter'
    require(digest(folder/'adapter_model.safetensors') == ADAPTER_SHA256, 'Wrong Round 2 adapter')
    require(digest(folder/'adapter_config.json') == '00f29fd55021cefe8a57caa4006c2eac8f31a2176819949ac97a4cec1f42748a', 'Wrong adapter config')
    cfg = read(folder/'adapter_config.json')
    require(cfg['revision'] == MODEL_REVISION and cfg['base_model_name_or_path'] == MODEL_ID, 'Wrong base model')
    print('Verified Round 2 adapter', ADAPTER_SHA256)


def check_data():
    manifest = read(TRAIN/'dataset-manifest.json')
    data = {}
    for key, count in manifest['counts'].items():
        p = TRAIN/(key+'.json')
        data[key] = read(p)
        require(len(data[key]) == count and digest(p) == manifest['sha256'][key], 'Changed split '+key)
    for field in ('family', 'question', 'candidate'):
        seen = set()
        for split, rows in data.items():
            values = {re.sub(r'[\s\u200b។,.]+', '', unicodedata.normalize('NFC', row[field])).casefold() for row in rows}
            require(not seen.intersection(values), 'Overlap in '+field+' for '+split)
            seen.update(values)
    worker = ast.parse((TRAIN/'train.py').read_text(encoding='utf-8'))
    embedded = next(ast.literal_eval(node.value) for node in worker.body if isinstance(node, ast.Assign)
                    and any(isinstance(t,ast.Name) and t.id == 'DATA' for t in node.targets))
    require(data == embedded, 'Training worker and JSON splits disagree')
    print('Verified Round 2 data', manifest['counts'], 'with no cross-split family, question or candidate-answer matches.')


def check_benchmark():
    for name,expected in read(TEST/'lock.json').items():
        require(digest(TEST/name)==expected,'Changed benchmark file '+name)
    with zipfile.ZipFile(TEST/'bundle.zip') as z:
        require(sha256(z.read('adapter/adapter_model.safetensors')).hexdigest() == ADAPTER_SHA256, 'Benchmark adapter mismatch')
    print('Verified frozen benchmark inputs and adapter.')


def check():
    check_model()
    check_data()
    check_benchmark()
    from deploy.colab_demo import bundle
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'catalog.zip'
        bundle(path)
        with zipfile.ZipFile(path) as archive:
            require(archive.testzip() is None and 'sampheas_ai/feedback_review.py' in archive.namelist(), 'Bad Colab payload')
            for table in ('voice_roles.psv', 'voice_topics.psv', 'voice_special.psv'):
                require('sampheas_ai/'+table in archive.namelist(), 'Missing interview bank file '+table)
            require(sha256(archive.read('adapter/adapter_model.safetensors')).hexdigest()==ADAPTER_SHA256, 'Bad Colab adapter')
            print('Colab upload staged locally and checked. No data sent.')
    run(*LOCAL,'config','--quiet')
    print('Docker Compose configuration OK. Colab CLI',shutil.which('colab') or 'missing (optional for local mode)')


def scores():
    rows=read(TEST/'scored.json')
    require(len(rows)==len({r['id'] for r in rows})==170,'Expected 170 unique saved cases')
    print('Saved results only. No new inference.')
    for group in ['overall', 'typo', 'behavioral']:
        sample=[r for r in rows if group=='overall' or r['group']==group]
        for arm in ('rules','before','gemma'):
            n=sum(r[arm]['pass'] for r in sample)
            print(f'{group:12} {arm:7} {n:3}/{len(sample):3}  {n/len(sample):5.1%}')


def api(route, payload=None, port=PORT):
    body=json.dumps(payload).encode() if payload is not None else None
    req=Request(f'http://127.0.0.1:{port}/api/'+route,body,headers={'Content-Type':'application/json'})
    with urlopen(req, timeout=210 if port==8766 else 15) as res:
        return json.load(res)


def smoke():
    runtime=api('runtime')
    require(runtime['interview']=='rules' and not runtime['remote_interview'],'Expected local rules')
    reply=api('practice/start',{'text':'បុគ្លលិកឃាំ្លង'})
    order=[item['category'] for item in reply['questions']]
    require(reply['role_id']=='warehouse_assistant' and order==['general','behavioral','technical','technical'],'Unexpected career or question sequence')
    print(reply['role_id'],order)
    result=api('practice/turn',dict(question_id='V3-DA-002',answer='យើងយកថ្ងៃមួយមកផ្ទៀង ហើយឯកភាពដកការលុបចោល។',feedback_mode='rules',allow_follow_up=False))
    require(result['feedback_source']=='rules' and result['feedback_transport']=='local' and result['feedback'],'Unexpected feedback route')
    print('PASS local rules and Khmer feedback route.',result['feedback'])


def main():
    choices=['check','local','test','logs','stop','voice','colab','self-test','verify','scores','train','evaluate']
    parser=argparse.ArgumentParser(description=__doc__,epilog='See COMMANDS.md for the workflow. Only colab, self-test, train and evaluate request a T4.')
    parser.add_argument('action',choices=choices)
    a=parser.parse_args().action
    if a=='check': check()
    elif a=='voice':
        python=ROOT/'.venv-web/bin/python'
        require(python.is_file() and shutil.which('ffmpeg'), 'Set up .venv-web and FFmpeg using the voice section of README.md.')
        os.chdir(ROOT)
        run(str(python),'-c','from sampheas_ai.voice import speech_available; import sys; sys.exit(0 if speech_available() else "Missing Khmer speech models or voice dependencies")')
        run('npm','--prefix','web','run','build')
        print('Voice interview with local speech and rules: http://127.0.0.1:8767/?mode=voice',flush=True)
        os.execv(str(python), [str(python),'-B','-m','uvicorn','sampheas_ai.web:app','--host','127.0.0.1','--port','8767'])
    elif a=='scores': scores()
    elif a=='local':
        run(*LOCAL,'up','-d','--build','--wait')
        print(f'Open http://127.0.0.1:{PORT}/?mode=practice')
    elif a=='test': smoke()
    elif a=='stop': run(*LOCAL,'down')
    elif a=='logs': run(*LOCAL,'logs','--tail','40','-f','web')
    elif a=='verify':
        info=api('runtime',port=8766)
        require(info.get('remote_interview') and info.get('colab_online'),'No active Colab bridge on 8766')
        run('docker','compose','-p','sampheas-colab','-f',str(ROOT/'compose.yaml'),'exec','-T','web','python','-m','deploy.check_model')
    elif a in ('colab','self-test'):
        check_model()
        require(shutil.which('colab'), 'Colab CLI missing. See COMMANDS.md')
        run('docker','info','--format','{{.ServerVersion}}')
        os.chdir(ROOT)
        os.execv(sys.executable,[sys.executable,'-m','deploy.colab_demo']+(['--self-test'] if a=='self-test' else []))
    elif a in ('train','evaluate'):
        from deploy.colab_job import job
        if a=='train': check_data()
        else: check_benchmark()
        job(a)


if __name__=='__main__':
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f'Command failed with exit code {exc.returncode}. See COMMANDS.md for troubleshooting.')
    except OSError as exc:
        sys.exit(f'{exc}. Check the app port, Docker Desktop and COMMANDS.md.')
    except KeyboardInterrupt:
        sys.exit(130)
