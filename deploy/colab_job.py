"""Run one opt-in training or evaluation job in a fresh T4 session."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/'output/runs'


def validate(folder, mode):
    if mode == 'evaluate':
        rows = [json.loads(x) for x in (folder/'results.jsonl').read_text().splitlines()]
        ids = {x['id'] for x in json.loads((ROOT/'output/holdout170/inputs.json').read_text())}
        expected = {(arm, i) for i in ids for arm in ('rules','gemma')}
        if len(rows)!=340 or {(x['system'],x['id']) for x in rows}!=expected:
            raise RuntimeError('Incomplete evaluation. Saved rows are retained for inspection.')
        print('Retrieved 170 pairs. Review the new responses using output/holdout170/scoring.md before reporting a new score.')
    else:
        metrics = json.loads((folder/'feedback-results.json').read_text())
        key = folder/'gemma-feedback-adapter/adapter_model.safetensors'
        if (sha256(key.read_bytes()).hexdigest()!=metrics['adapter_sha256']
                or metrics['completed_updates']!=72 or len(metrics['after'])!=7):
            raise RuntimeError('New training artifacts failed validation.')
        print('Downloaded and verified new adapter. Selected step',metrics['selected_step'])


def job(mode):
    if mode not in ('train','evaluate') or not shutil.which('colab'):
        raise SystemExit('Expected train or evaluate and a working Colab CLI.')
    train = mode=='train'
    src = ROOT/'output'/('gemma_round2' if train else 'holdout170')
    remote = '/content/'+('sampheas_gemma_feedback' if train else 'sampheas170')
    worker = 'train.py' if train else 'run170.py'
    session = 'sampheas-'+mode+'-'+uuid.uuid4().hex[:8]
    dest = RESULTS/(datetime.now().strftime('%Y%m%d-%H%M%S-')+session)
    dest.mkdir(parents=True)
    print('New T4 job',session,'| Local output',dest,flush=True)
    def cli(command,*args):
        subprocess.run(['colab',command,'--session',session,*map(str,args)],check=True)
    def fetch(name):
        output = dest/name
        output.parent.mkdir(exist_ok=True,parents=True)
        cli('download',remote+'/'+name,output)
    cli('new','--gpu','T4')
    try:
        cli('exec','--file',src/'setup.py','--timeout','900')
        cli('upload',src/worker,'/content/'+worker)
        if not train:
            cli('upload',src/'bundle.zip','/content/paired170.zip')
        script=dest/'run_on_colab.py'
        script.write_text('import os,sys,subprocess\n'
                          'env=dict(os.environ,TOKENIZERS_PARALLELISM="false",PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")\n'
                          f'subprocess.run([sys.executable,"-u","/content/{worker}"],env=env,check=True)\n')
        try:
            cli('exec','--file',script,'--timeout','1800')
        except (KeyboardInterrupt,subprocess.CalledProcessError):
            print('Trying to save partial progress before shutting down.', flush=True)
            try:
                fetch('feedback-results.json' if train else 'results.jsonl')
            except subprocess.CalledProcessError:
                print('Could not retrieve partial progress.',file=sys.stderr)
            raise
        if train:
            for name in ['feedback-results.json','gemma-feedback-adapter/adapter_config.json',
                         'gemma-feedback-adapter/adapter_model.safetensors']:
                fetch(name)
            cli('upload',src/'plot_feedback_losses.py',remote+'/plot_feedback_losses.py')
            plot=dest/'plot_on_colab.py'
            plot.write_text(f'import sys,subprocess\nsubprocess.run([sys.executable,"{remote}/plot_feedback_losses.py"],check=True)\n')
            cli('exec','--file',plot,'--timeout','120')
            fetch('gemma-feedback-training-validation-loss.png')
        else:
            fetch('results.jsonl')
        validate(dest,mode)
    finally:
        print('Stopping only',session,flush=True)
        cli('stop')
