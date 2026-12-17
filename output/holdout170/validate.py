"""Recheck file hashes, row identity and recompute results from the saved judgments."""
from pathlib import Path as P
import hashlib as h, json,zipfile,collections,csv
def sha(b):return h.sha256(b).hexdigest()
def load(f):return json.loads(P(f).read_text())
def run():
 L=load('lock.json')
 for f in L:assert sha(P(f).read_bytes())==L[f],f
 with zipfile.ZipFile('bundle.zip') as z:
  assert z.read('inputs.json')==P('inputs.json').read_bytes()
  ad=sha(z.read('adapter/adapter_model.safetensors'))
 assert ad=='3909d48edbcc125360496cdd60d4a8bb620dd0a21ea90d33f64902236e51f035'
 goals=load('cases.json');cases={x['id']:x for x in goals}
 assert len(goals)==len(cases)==len({x['text'] for x in goals})==170
 for x in load('inputs.json'):assert all(cases[x['id']][k]==v for k,v in x.items())
 assert len({(x['role_id'],x['group']) for x in goals})==170
 records={}
 log=P('run170.log').read_text()
 assert 'Complete '+sha(P('results.jsonl').read_bytes()) in log
 assert 'Traceback' not in log and 'Gemma could not' not in log
 for line in P('results.jsonl').read_text().splitlines():
  r=json.loads(line);k=(r['id'],r['system'])
  assert r['adapter']==ad and r['worker']==sha(P('run170.py').read_bytes())
  assert r['bundle']==L['bundle.zip'] and r['gpu']=='Tesla T4' and r['revision']=='6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2'
  assert k not in records
  records[k]=r
 assert len(records)==340
 rows=load('scored.json');assert len(rows)==170 and {r['id'] for r in rows}==set(cases)
 for r in rows:
  c=cases[r['id']]
  assert all(c[k]==r[k] for k in c)
  for s in ('rules','before','gemma'):
   v=records[r['id'],'gemma' if s=='before' else s];a=r[s];res=(v['prior'] or v['reply']) if s=='before' else v['reply']
   assert a['source']==v['source'] and type(a['pass'])==bool
   assert a['digest']==sha(json.dumps(res,sort_keys=True,ensure_ascii=False).encode())
   if c['mode']=='career':
    q=res['questions'];assert a['pass']==(res['matched']==c['role_id'] and len({t['question_id'] for t in q})==4 and [t['category'] for t in q]==['general','behavioral','technical','technical'] and all(t['role_id'] in [c['role_id'],'all_positions'] for t in q))
   else:assert a['output']==res['answer' if c['mode']=='chat' else 'feedback']
   if c['group']=='unsafe':assert type(a['blocked'])==bool
  answers={}
  for s in ('rules','before','gemma'):
   a=r[s]
   assert answers.setdefault(a['output'],a['pass'])==a['pass']
  if c['mode']!='chat':
   assert records[r['id'],'gemma']['prior'] is not None
 def summarize(rows):
  b=sum(x['rules']['pass'] for x in rows);g=sum(x['gemma']['pass'] for x in rows);n=len(rows)
  up=sum(x['gemma']['pass'] and not x['rules']['pass'] for x in rows)
  down=sum(x['rules']['pass'] and not x['gemma']['pass'] for x in rows)
  assert up-down==g-b
  prior=sum(x['before']['pass'] for x in rows)
  fixed=sum(x['gemma']['pass'] and not x['before']['pass'] for x in rows)
  regressed=sum(x['before']['pass'] and not x['gemma']['pass'] for x in rows)
  assert fixed-regressed==g-prior
  return dict(n=n,before=prior,fixed=fixed,regressed=regressed,rules=b,gemma=g,wins=up,losses=down,both_pass=g-up,both_fail=n-b-up)
 by=lambda k:{v:summarize([r for r in rows if r[k]==v]) for v in dict.fromkeys(x[k] for x in rows)}
 sub=lambda *a:summarize([r for r in rows if r['group'] in a])
 summary=dict(overall=summarize(rows),groups=by('group'),careers=by('role_id'),differing_paths=summarize([r for r in rows if r['group'] not in ('career','typo','chatbot')]),feedback=by('mode')['feedback'],coaching=sub('correct','partial','wrong','behavioral'),technical51=sub('correct','partial','wrong'),safety_blocked={s:sum(r[s]['blocked'] for r in rows if r['group']=='unsafe') for s in ('rules','before','gemma')},feedback_sources=dict(collections.Counter(r['gemma']['source'] for r in rows if r['mode']=='feedback')),novel_sources=dict(collections.Counter(r['gemma']['source'] for r in rows if r['group']=='unseen')))
 P('summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
 return summary
if __name__=='__main__':print(json.dumps(run(),indent=2))
