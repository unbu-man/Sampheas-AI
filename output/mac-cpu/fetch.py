"""Resume exact pinned text model shards in ranges. Verify full LFS SHA256 before use."""
import concurrent.futures as futures, time, os, subprocess, hashlib, json, threading, random, re, sys
from pathlib import Path
from get import files, model, rev
CHUNK=12*1024**2
root=Path('weights')
def fetch(num):
    meta=next(f for f in files if f['rfilename'].startswith('model-%05d'%num))
    total=meta['size']
    target=root/meta['rfilename']
    expected=meta['lfs']['sha256']
    if target.exists():
        with target.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected
        print('Verified',target);return
    folder=root/f'chunks-{num}'
    folder.mkdir(exist_ok=True)
    dest=target.with_suffix('.safetensors.part')
    url='https://huggingface.co/'+model+'/resolve/'+rev+'/'+target.name+'?download=true'
    status=folder/'received.txt'
    cursor=folder/'start.txt'
    if not cursor.exists():cursor.write_text(str(dest.stat().st_size if dest.exists() else 0))
    start=int(cursor.read_text())
    done=set(map(int,status.read_text().split())) if status.exists() else set()
    synced=threading.Lock()
    tasks=[off for off in range(start,total,CHUNK) if off not in done]
    overall=sum(min(total-off,CHUNK) for off in tasks)
    start_time=time.time()
    print('Starting',target,'remaining',round(overall/1e6),'MB',flush=True)
    dest.touch(exist_ok=True)
    with dest.open('r+b') as out:
        def get_part(off):
            end=min(off+CHUNK,total)
            tmp=folder/str(off)
            headers=folder/(str(off)+'.headers')
            for attempt in range(30):
                frombyte=off+(tmp.stat().st_size if tmp.exists() else 0)
                if frombyte==end:break
                piece=folder/(str(off)+'.piece')
                p=subprocess.run(['curl','--silent','--fail','--location','--range',f'{frombyte}-{end-1}','--connect-timeout','15','--max-time','90','--speed-time','20','--speed-limit','8192','--max-filesize',str(end-frombyte),'-D',str(headers),'-o',str(piece),url])
                good=headers.exists() and f'content-range: bytes {frombyte}-{end-1}/{total}' in headers.read_text(errors='replace').lower()
                headers.unlink(missing_ok=True)
                if good and piece.exists() and 0<piece.stat().st_size<=end-frombyte:
                    with tmp.open('ab') as f:f.write(piece.read_bytes())
                piece.unlink(missing_ok=True)
                if tmp.exists() and tmp.stat().st_size==end-off:break
                time.sleep(min(15,1+attempt)+random.random())
            if not tmp.exists() or tmp.stat().st_size!=end-off:raise RuntimeError(f'Range incomplete at {off}')
            buf=tmp.read_bytes()
            with synced:
                assert os.pwrite(out.fileno(),buf,off)==len(buf)
                with status.open('a') as s:s.write(str(off)+'\n')
                done.add(off)
                tmp.unlink()
                left=sum(min(total-k,CHUNK) for k in tasks if k not in done)
                print(num, 'MB remaining',round(left/1e6), 'MB/s',round((overall-left)/1e6/(time.time()-start_time),2),flush=True)
        with futures.ThreadPoolExecutor(max_workers=int(os.getenv('WORKERS','10'))) as pool:
            list(pool.map(get_part,tasks))
    with dest.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected
    dest.rename(target)
    print('Verified SHA-256',target,expected,flush=True)
if __name__ == '__main__':
    from get import get
    for entry in files:
        if entry['rfilename'].endswith(('.json','.jinja')):
            get(entry)
    for num in [2,1]:
        fetch(num)
