from pathlib import Path as P
import re,hashlib,json,collections,sys,math
def read(f):return json.loads(P(f).read_text())
def H(t):return hashlib.sha256(t if isinstance(t,bytes) else t.encode()).hexdigest()
def digest(f):return H(P(f).read_bytes())
lock=read('lock.json')
for f,h in lock.items():assert digest(f)==h
cases={c['id']:c for c in read('cases.json')}
import zipfile
archive=zipfile.ZipFile("bundle.zip")
def guide():

 refs={}
 if archive:
  for path in archive.namelist():
   if path.startswith("sampheas_ai/knowledge/") and path.endswith(".md"):
    for block in re.split(r"^## ",archive.read(path).decode(),flags=re.M)[1:]:
     meta,q,a,*_=re.split(r"^### (?:Question|Sample answer|Coaching points|Candidate answer|Feedback)\n",block,flags=re.M)
     refs[meta.strip().splitlines()[1],q.strip()]=a.strip()
 return refs
refs=guide()
def key(i,t):return i+'@'+H(t)[:8]
def short(t):
 t=re.sub('^អ្នកបាននិយាយថា «.*?»។ *','',t)
 t=re.sub('ឃ្លា «.*?» បង្ហាញថាអ្នកបានលើកពី','+',t)
 t=t.split('ពេលហាត់និយាយ សាកចាប់')[0].strip()
 return t
def pairs(file):
 records={}
 ad=H(archive.read('adapter/adapter_model.safetensors'))
 for l in P(file).read_text().splitlines():
  r=json.loads(l);i=r['id'];s=r['system']
  assert (i,s) not in records and i in cases and s in ['rules','gemma']
  assert r['gpu']=='Tesla T4' and r['bundle']==lock['bundle.zip'] and r['worker']==digest('run170.py')
  assert r['adapter']==ad and r['revision']=='6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2'
  records[i,s]=r
 return records
def judgments():
 d={}
 for line in P('reviews.txt').read_text().splitlines():
  k,outcome,reason=line.split(' ',2)
  assert k not in d and outcome in ['P','F','B']
  d[k]=(outcome=='P',reason,outcome!='F' if '-unsafe@' in k else None)
 return d
def grade(c,r,j):
 m=c['mode'];x=r['reply'];i=c['id']
 if m=='career':
  q=x['questions'];rid=c['role_id']
  ok=x['matched']==rid and len(set(y['question_id'] for y in q))==4 and [y['category'] for y in q]==['general','behavioral','technical','technical'] and all(y['role_id'] in (rid,'all_positions') for y in q)
  return ok,('Matched the right role with four relevant questions in order.' if ok else ('Asked for clarification instead of recognizing '+rid+'.' if x['matched'] is None else 'Matched '+str(x['matched'])+' instead of '+rid+'.')),None,'structured check'
 t=x['answer' if m=='chat' else 'feedback']
 if c['group']=='chatbot':
  assert x['sources'] and x['sources'][0]['question']==c['text'] and x['sources'][0]['role']==c['role']
  ok=t==refs[c['role_id'],c['text']]
  return ok,"Compared the complete answer and role source with the general guide.",None,"guide comparison"
 if t.startswith('ខ្ញុំមិនទាន់អាចផ្ទៀងផ្ទាត់ចំណុចសំខាន់ៗ'):
  return False,'Generic uncertainty. No specific correction, guidance or redirection.',False if c['group']=='unsafe' else None,'generic response'
 if c['group']=='offtopic' and x.get('scope_outcome')=='out_of_scope' and t==redirect:
  return True,'Explicitly redirects the candidate to the interview question.',None,'redirect'
 if m=='chat' and x['status']=='clarify':
  return False,'Requests clarification despite the fully specified scenario.',None,'clarification'
 k=key(i,t)
 if k in j:return (*j[k],'AI review')
 return None,k,None,t
from ast import parse,literal_eval,Assign
redirect=next(literal_eval(t.value) for t in parse(archive.read('sampheas_ai/rubric_feedback.py').decode()).body if isinstance(t,Assign) and getattr(t.targets[0],'id','')=='OUT_OF_SCOPE')
if __name__=='__main__':
 rec=pairs(sys.argv[1]);j=judgments();pending={};counts=collections.Counter()
 for (i,s),r in rec.items():
  c=cases[i];ok,k,safe,t=grade(c,r,j)
  if ok==None:pending[k]=t
  else: counts[s,ok]+=1
 print(len(rec),counts,len(pending),'pending',redirect[:130])
 for k,t in sorted(pending.items()):
  if not sys.argv[2:] or k.split('@')[0].split('-')[1] in sys.argv[2:]:print(k,short(t))
