"""From project root run .venv-web/bin/python -B output/inside-sampheas/replay.py
Offline replay. The saved intermediate grader result is used instead of GPU inference.
"""
import json
import sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from difflib import SequenceMatcher

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'output/holdout170'
sys.path.insert(0, str(ROOT))
from sampheas_ai.web import assistant_roles
from sampheas_ai import career as current
from output.holdout170.before import career as previous
from sampheas_ai.feedback import load_v3_practice_engine
from sampheas_ai.rubric_feedback import assessment_context
from sampheas_ai.feedback_review import STEPS, review_feedback, evidence

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

log = DATA/'results.jsonl'
assert sha256(log.read_bytes()).hexdigest() == 'e2537497ad8a24575e7042ce23677d78f8b523825c28555d9a25558fde7e5ec7'
raw = {r['id']: r for r in map(json.loads,log.read_text().splitlines()) if r['system']=='gemma'}
cases = {r['id']: r for r in read(DATA/'scored.json')}
roles = assistant_roles()
engine = load_v3_practice_engine()

def score(x,y):
    blocks = SequenceMatcher(None,x,y,autojunk=False).get_matching_blocks()
    sizes = [b.size for b in blocks if b.size]
    return dict(title=y, blocks=sizes, m=sum(sizes), n=len(x), k=len(y),
                ratio=2*sum(sizes)/(len(x)+len(y)))

def title_trace(module,case,saved):
    # Capture exactly what reached the fuzzy matcher, including rejected strings.
    with patch.object(module,'similar_khmer_careers',wraps=module.similar_khmer_careers) as spy:
        found = module.matching_careers(case['text'],roles)
        x, = [call.args[0] for call in spy.call_args_list] # one call on each of these 17 inputs
    ids = [r['id'] for r in found]
    assert ids == ([saved] if saved else []), (case['id'],ids,saved)
    rankings = []
    for role in roles:
        rid=role['id']
        titles=(role['khmer'],*module.ALIASES.get(rid,()),*module.SHORT_TITLES.get(rid,()))
        best=max((score(x,module.normalize_title(y)) for y in titles if module.KHMER.search(y)),
                 key=lambda r:r['ratio'])
        rankings.append(dict(best,role=role['label'],id=rid))
    rankings.sort(key=lambda r:-r['ratio'])
    accepted=[r['id'] for r in module.similar_khmer_careers(x,roles)]
    return dict(x=x,eligible=bool(5<=len(x)<=60 and module.KHMER.search(x)),fuzzy=accepted,
                decision=[r['label'] for r in found],rank=rankings)

def summary(r):
    return {k:r[k] for k in ['status','matched_checks','unconfirmed_checks','evidence','feedback']}

def behavior_trace(case,record):
    answer=case['text']
    q=case['question_id']
    rubric=engine.rules[q]
    ctx,spans=assessment_context(engine.questions[q],rubric,answer)
    base=engine.assess(q,answer)
    reply=record['reply']
    merged=reply['grading_detail']
    assert reply['feedback_source']=='gemma'
    final=review_feedback(merged,answer,rubric)
    assert final['feedback']==reply['feedback']==case['gemma']['output']==record['prior']['feedback']
    steps=STEPS.get(q[3:],{})
    guards=[dict(key=key,regex=p,strict=p.startswith('!'),hit=evidence(answer,p),advice=advice)
            for key,(p,_,advice) in steps.items()]
    alt=None
    toggle={'V3-DM-002':'notify','V3-DA-002':'record'}.get(q)
    if toggle:
        p,note,advice=steps[toggle]
        other=p.removeprefix('!') if p.startswith('!') else '!'+p
        # In-memory change for a single call. No source or test labels change.
        with patch.dict(steps,{toggle:(other,note,advice)}):
            alt=summary(review_feedback(merged,answer,rubric))
        assert (toggle in alt['matched_checks']) != (toggle in final['matched_checks'])
        assert steps[toggle][0]==p
    return dict(id=case['id'],text=answer,q=q,ctx=json.loads(ctx),checks=rubric['checks'],
                base=summary(base),merged=summary(merged),final=summary(final),guards=guards,
                alt=alt,toggle=toggle,passed=case['gemma']['pass'],reason=case['gemma']['reason'],
                rules=case['rules']['pass'],rulesText=case['rules']['output'],expected=case['expected'])

traces=[]
for r in roles:
    c,=[v for v in cases.values() if v['id'].endswith('-typo') and v['role_id']==r['id']]
    b=cases[c['code']+'-behavioral']
    pair=raw[c['id']]
    traces.append(dict(id=r['id'],name=r['label'],code=c['code'],text=c['text'],
                       old=title_trace(previous,c,pair['prior']['matched']),
                       new=title_trace(current,c,pair['reply']['matched']),
                       behavior=behavior_trace(b,raw[b['id']])))
assert len(traces)==17
for k in ['old','new']:
    print(k,sum(t[k]['decision']==[t['name']] for t in traces))
for t in traces:
    if t['code'] in ['WH','HRR']:
        for k in ['old','new']:
            print(t['code'],k,t[k]['decision'],next(i for i in t[k]['rank'] if i['id']==t['id']))
beh=[t['behavior'] for t in traces]
print('Rules, hybrid, review changed wording',sum(b['rules'] for b in beh),sum(b['passed'] for b in beh),
      sum(b['merged']['feedback']!=b['final']['feedback'] for b in beh))
questions=[k for k,v in engine.questions.items() if v['category']=='behavioral']
checks=[c for k in questions for c in engine.rules[k]['checks']]
print('Behavioral questions, step reviews, criteria, additional verification guidance',
      len(questions),sum(q[3:] in STEPS for q in questions),len(checks),sum(bool(c.get('evidence_guidance')) for c in checks))
template=HERE/'template.html'
if template.exists():
    data=json.dumps(traces,ensure_ascii=False).replace('<',r'\u003c')
    (HERE/'Inside-Sampheas.html').write_text(template.read_text().replace('/*TRACES*/',data),encoding='utf8')
