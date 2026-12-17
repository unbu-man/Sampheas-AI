import os, json, sys, hashlib, time, subprocess
from pathlib import Path
os.chdir(Path(__file__).parent)
model='unsloth/gemma-4-E4B-it-unsloth-bnb-4bit'
rev='6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2'
def curl(url,target,*opts):
    subprocess.run(['curl','--fail','--silent','--show-error','-L','--retry','3','--connect-timeout','20',*opts,'-o',str(target),url],check=True)
if not Path('files.json').exists():curl('https://huggingface.co/api/models/'+model+'/revision/'+rev+'?blobs=true','files.json')
files=json.loads(Path('files.json').read_text())['siblings']
def get(f):
    name=f['rfilename']
    if not name.endswith(('.safetensors','.json','.jinja')):return
    dest=Path('weights')/name
    dest.parent.mkdir(exist_ok=True)
    url='https://huggingface.co/'+model+'/resolve/'+rev+'/'+name+'?download=true'
    if not dest.exists():
        print('Downloading',name,flush=True)
        partial=dest.with_suffix(dest.suffix+'.part')
        curl(url,partial,'--continue-at','-','--speed-limit','1024','--speed-time','45')
        if partial.stat().st_size!=f['size']:raise ValueError((name,partial.stat().st_size))
        if f.get('lfs'):
            with partial.open('rb') as stream:
                assert hashlib.file_digest(stream,'sha256').hexdigest()==f['lfs']['sha256']
        partial.rename(dest)
        print('Verified',name,flush=True)
if __name__=='__main__':
    import concurrent.futures as c
    with c.ThreadPoolExecutor(3) as pool:
        list(pool.map(get,sorted(files,key=lambda f:f['size'])))
