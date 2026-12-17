"""Speech smoke test for one domain-specific question per career."""
import json,sys,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from sampheas_ai import web,voice
engine=web.load_v3_practice_engine()
alternate='--alternate' in sys.argv
scripts=dict(line.split('|') for line in (here/'alternate.txt').read_text().splitlines())
behavioral='--behavioral' in sys.argv
targets={}
if behavioral:
    for line in (here/'behavioral.txt').read_text().splitlines():
        key,step,script=line.split('|')
        targets[key]=(step,script)
folder=here/('behavioral-clips' if behavioral else 'alternate-clips' if alternate else 'clips')
folder.mkdir(exist_ok=True)
results=[]
for qid,row in engine.questions.items():
    if behavioral and qid not in targets:continue
    if not behavioral and not qid.endswith('-380'):continue
    expected=engine.rules[qid]['checks'][1]['advice']
    part=row['answer'].split('។')[0]+'។'
    first=True
    if behavioral:
        step,part=targets[qid]
        first=step=='first'
        expected=engine.rules[qid]['checks'][int(first)]['advice']
    elif alternate:
        code=qid.split('-')[1]
        first=code not in {'DA','MD','ID','CSD','CS','WH','DS'}
        part=scripts[code]
        expected=engine.rules[qid]['checks'][int(first)]['advice']
    file=folder/(qid+'.webm')
    if not file.exists():
        subprocess.run(['ffmpeg','-loglevel','error','-i','pipe:0','-af','adelay=500,apad=pad_dur=1.6','-ar','48000','-c:a','libopus','-b:a','64k',str(file)],input=voice.synthesize(part),check=True)
    raw=[]
    transcript=voice.transcribe(file.read_bytes(),'audio/webm',context='behavioral' if behavioral else None,originals=raw)
    result=web.voice_answer(web.VoiceAnswer(question_id=qid,answer=transcript))
    actual=(result['follow_up'] or {}).get('text')
    record=dict(id=qid,career=row['role'],question=row['question'],script=part,transcript=transcript,
                expected=expected,actual=actual,matched=result['matched_checks'],
                passed=actual==expected and result['matched_checks']==['first' if first else 'second'])
    results.append(record)
    print(qid,record['passed'],flush=True)
    (here/('behavioral.json' if behavioral else 'alternate.json' if alternate else 'speech.json')).write_text(json.dumps(results,ensure_ascii=False,indent=2))
assert len(results)==17
print('Targeted voice probes',sum(r['passed'] for r in results),'of 17')
