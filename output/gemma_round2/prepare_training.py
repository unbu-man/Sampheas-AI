from pathlib import Path as P
import json,ast,re,hashlib,unicodedata
def norm(v):return re.sub(r'[\s\u200b។,.]+','',unicodedata.normalize('NFC',v)).casefold()
old=P('../gemma_t4_training/train.py').read_text()
data=ast.literal_eval(old.splitlines()[1][7:])
roles={r['question_id'].split('-')[1]:r['role'] for r in json.loads(P('../colab_khmer_repair_holdout/cases.json').read_text())}
add=[]
for line in P('additions.txt').read_text().splitlines():
 if line.startswith('#'):
  code,family,q=line[1:].split('|');continue
 a,f=line.split('|')
 add.append(dict(id=f'B2T-{len(add)+1:02}',family=family,role=roles[code],question=q,candidate=a,feedback=f,source="behavioral round 2"))
assert len(add)==37 and len({r['role'] for r in add})==17
data['train']+=add
fresh=json.loads(P('gold.json').read_text())['cases']
for key in ['family','question','candidate']:
 sets=[set(norm(row[key]) for row in rows) for rows in data.values()]
 for i,x in enumerate(sets):
  for y in sets[i+1:]:assert not x&y
 if key=='candidate':
  assert len(sets[0])==72 and not set(norm(r['answer']) for r in fresh)&set.union(*sets)
 if key=='question':
  print('overlap',len(set(norm(r['question']) for r in fresh)&sets[0]))
  assert not set(norm(r['question']) for r in fresh)&set(norm(r[key]) for r in add)
sha={}
for k,v in data.items():
 b=json.dumps(v,ensure_ascii=False,indent=2).encode()
 sha[k]=hashlib.sha256(b).hexdigest()
 P(k+'.json').write_bytes(b)
P('dataset-manifest.json').write_text(json.dumps(dict(sha256=sha,counts={k:len(v) for k,v in data.items()},added=len(add),new_scenarios=len({x['family'] for x in add})),indent=2))
P('Khmer-training.md').write_text('# Khmer behavioral feedback training\n\n'+''.join('## '+r['id']+' '+r['role']+'\n\n'+r['question']+'\n\n**ចម្លើយ**\n\n'+r['candidate']+'\n\n**មតិកែលម្អ**\n\n'+r['feedback']+'\n\n' for r in data['train']))
s=f"DATASET_SHA256 = {sha!r}\nDATA = {data!r}\n"+old.split('\n',2)[2].replace('len(train)==35','len(train)==72')
P('train.py').write_text(s);compile(s,'train','exec')
