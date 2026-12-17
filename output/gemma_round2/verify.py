from review import *
import math,ast
def check_training():
 r=read('feedback-results.json')
 assert r['spec']['gpu']=='Tesla T4' and r['completed_updates']==72
 assert r['spec']['revision']=='6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2'
 hist=r['history']
 tr=[v for v in hist if 'train_loss' in v]
 valid=[v for v in hist if 'validation_loss' in v]
 assert [v['step'] for v in tr]==list(range(1,73))
 assert [v['step'] for v in valid]==list(range(0,73,9))
 assert min(valid,key=lambda v:v['validation_loss'])['step']==r['selected_step']
 assert all(math.isfinite(v['train_loss']) and v['grad_norm']>0 for v in tr)
 assert sum(v['rows'] for v in tr)==144
 print('Validation',valid,'last training',tr[-1],'selected',r['selected_step'])
 assert digest('gemma-feedback-adapter/adapter_model.safetensors')==r['adapter_sha256']
 ds=ast.literal_eval(P('train.py').read_text().splitlines()[1][7:])
 for split,h in r['spec']['dataset_sha256'].items():
  assert digest(split+'.json')==h and ds[split]==read(split+'.json')
 assert not set(c['answer'] for c in cases)&{t['candidate'] for v in ds.values() for t in v}
 assert set(r['before'])==set(r['after'])==set(read('heldout-rubric.json'))
 return r
if __name__=='__main__':
 r=check_training()
 for s in ['base','tuned']:
  res=get_results(s)
  print(s,collections.Counter(v['feedback_source'] for v in res.values()))
 assert P('base.jsonl').read_bytes().startswith(P('partial.jsonl').read_bytes()) if P('partial.jsonl').exists() else True
 assert hashlib.sha256(b''.join(P('judgments.txt').read_bytes().splitlines(True)[:51])).hexdigest()==P('base-grades.sha256').read_text().strip()
 assess()
