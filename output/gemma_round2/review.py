from pathlib import Path as P
import json,hashlib,collections,re,sys
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def read(p):return json.loads(P(p).read_text())
FALLBACK = "ខ្ញុំមិនទាន់អាចផ្ទៀងផ្ទាត់ចំណុចសំខាន់ៗក្នុងចម្លើយនេះបានច្បាស់ទេ។ សាកប្រៀបធៀបចម្លើយរបស់អ្នកជាមួយចម្លើយគំរូខាងក្រោម។"
DELIVERY = "ពេលហាត់និយាយ សាកចាប់ផ្ដើមដោយឆ្លើយត្រង់ទៅសំណួរ។ បន្ទាប់មកជ្រើសតែព័ត៌មានដែលគាំទ្រចម្លើយ ហើយនិយាយឱ្យខ្លីច្បាស់។"


def displayed(case, result):
    feedback = result["feedback"]
    if result["status"] == "needs_detail" and result["feedback_source"] == "rules":
        return FALLBACK
    if case["category"] == "general" and result["status"] == "coaching" and not result["unconfirmed_checks"]:
        return f"{feedback} {DELIVERY}"
    return feedback


manifest=read('freeze.json')
assert digest('gold.json')==manifest['gold']
cases=read('gold.json')['cases']
def get_results(which):
 ans={}
 for line in P(which+'.jsonl').read_text().splitlines():
  e=json.loads(line)
  assert e['bundle_sha256']==manifest['bundle'] and e['fixture_sha256']==manifest['cases']
  assert e['gpu']=='Tesla T4' and e['revision']=='6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2'
  assert e['id'] not in ans
  assert e['adapter_sha256']==(None if which=='base' else digest('gemma-feedback-adapter/adapter_model.safetensors'))
  ans[e['id']]=e['hybrid']
 assert set(ans)=={c['id'] for c in cases}
 for c in cases:
  assert ans[c['id']]['question']==c['question']
 return ans
def short(t):
 if t==FALLBACK:return 'GENERIC'
 return re.sub("ឃ្លា «.*?» បង្ហាញថាអ្នកបានលើកពី","+",re.sub('^អ្នកបាននិយាយថា «.*?»។ *','',t.replace(DELIVERY,''),count=1).strip())
def assess():
 b=get_results('base')
 t=get_results('tuned') if P('tuned.jsonl').exists() else {}
 decisions={}
 for l in P('judgments.txt').read_text().splitlines() if P('judgments.txt').exists() else []:
  k,score,why=l.split(' ',2)
  assert k not in decisions and score in ('P','F')
  decisions[k]=(score,why)
 records=[]
 for c in cases:
  i=c['id'];key=i[3:];first=displayed(c,b[i]);last=displayed(c,t[i]) if t else first
  second=key+'T' if first!=last else key
  for k,v in dict([(key,first),(second,last)]).items():
   if k not in decisions:print(k,short(v))
  if key in decisions and second in decisions:
   records.append(dict(**c,before=first,after=last,base_pass=decisions[key][0]=='P',tuned_pass=decisions[second][0]=='P',base_reason=decisions[key][1],tuned_reason=decisions[second][1],base_source=b[i]['feedback_source'],tuned_source=t[i]['feedback_source'] if t else None))
 if len(records)<51 or not t:return
 groups={}
 for name in ('correct','partial','wrong','interview','general','behavioral','technical','other_questions'):
  x=[r for r in records if name in ('interview',r['level'],r['category']) or (name=='other_questions' and r['question'] not in {i['question'] for i in read('train.json')})]
  groups[name]=dict(base=sum(i['base_pass'] for i in x),tuned=sum(i['tuned_pass'] for i in x),total=len(x))
 print(groups)
 print('Changed',sum(r['before']!=r['after'] for r in records))
 P('comparison.json').write_text(json.dumps(dict(groups=groups,records=records),ensure_ascii=False,indent=2))
if __name__=='__main__':assess()
