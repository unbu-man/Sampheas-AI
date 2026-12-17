"""Export the served interview questions and the matching test evidence."""
import json
import sys
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]))
from sampheas_ai import web
from sampheas_ai.voice_bank import TARGETS

bank=web.load_v3_practice_engine()
roles=web.assistant_roles()
questions=['# Sampheas-AI · Khmer interview practice',
    'Each career has eight general, eight behavioral and fourteen technical questions. The sample answers illustrate one possible response. The prompts below them help the interviewer ask about missing steps.',
    'The 406 additions include 51 individually written technical scenarios and 355 adaptations of workplace scenarios using career-specific tasks and vocabulary. These are drafts for Khmer speaker and subject expert review. The separate evaluation scenarios are excluded.']
seen=set()
for role in roles:
    rows=[r for r in bank.questions.values() if r['role_id']==role['id']]
    assert Counter(r['category'] for r in rows)==TARGETS
    questions.append(f"## {role['label']} · {role['khmer']}")
    n=0
    for category in TARGETS:
        questions.append('### '+category.title())
        for r in sorted(rows,key=lambda x:x['question_id']):
            if r['category']!=category: continue
            n+=1
            qid=r['question_id']
            seen.add(r['question'])
            questions.extend([f"#### {n}. {r['question']}","**ចម្លើយគំរូ**  \n"+r['answer']])
            cues=[c.get('discussion') or c['advice'] for c in bank.rules[qid]['checks']]
            questions.extend(['**ចំណុចសម្រាប់សួរបន្ថែម**\n\n'+'\n'.join('- '+c for c in dict.fromkeys(cues)),f'\u0060{qid}\u0060'])
assert len(seen)==510
(root/'Sampheas-510-Questions.md').write_text('\n\n'.join(questions)+'\n',encoding='utf-8')
def load(name):
    return json.loads((root/(name+'.json')).read_text())
browser=load('browser')
assert browser['reviewReloaded'] and browser['rotation']['unique']==30 and browser['rotation']['reset']
tests=[('speech-initial','Technical, first run'),('speech','Same clips after rule changes'),('alternate','Technical, different wording'),('behavioral','Behavioral, different scenarios')]
report=['# Sampheas-AI · Voice interview checks','15 December 2026 · Local Khmer speech recognition and rubric-based feedback',
    '## What worked',
    'All 17 careers completed 30 distinct questions before a repeat. On the 34 additional synthetic replies the interviewer recognized the intended step and asked for the missing step in **28 of 34 cases (82.4%)**. These are controlled examples from one synthetic voice. Human speech, accents and room noise remain untested.',
    '## Question selection and feedback',
    '- The rotation tests checked eight sessions per career. The first six had four questions each and the last two had three. A new cycle began after all 30.\n- All 510 full sample answers advanced without an extra question. For the 406 new prompts, omitting each of the two actions in turn produced 812 matching follow-ups. Supplying the missing action completed each case. These tests use the built-in examples and check consistency.\n- A temporary Chromium profile completed 30 Junior Data Analyst prompts using typed replies in the voice interface across eight reloads. The next interview reset the history. A separate simulated microphone test preloaded 29 IDs to force one specific remaining question. It confirmed the suggested career, submitted two unedited spoken answers, and retained three turns after reload.',
    '## Speech results',
    'A pass requires credit for the intended action only and a follow-up asking about the other action. The score measures both together. A correct follow-up by chance earns no credit. The first two rows reuse the same 17 recordings. The different-wording set also informed a narrower accounting check. No model training took place.',
    '| Test | Pass | Rate |\n| --- | ---: | ---: |']
scores=[]
for f,label in tests:
    data=load(f)
    assert len(data)==17
    passed=sum(d['passed'] for d in data)
    scores.append(f'| [{label}]({f}.json) | {passed}/17 | {100*passed/17:.1f}% |')
report[-1]+='\n'+'\n'.join(scores)
report.extend(['## Results by career','| Career | First run | Replay | New technical phrasing | Behavioral |\n| --- | --- | --- | --- | --- |'])
for role in roles:
    cells=[]
    for f,_ in tests:
        d,=[x for x in load(f) if x['career']==role['khmer']]
        cells.append('Pass' if d['passed'] else 'Miss')
    report[-1]+='\n| '+role['label']+' | '+' | '.join(cells)+' |'
report.extend(['## What the recognizer missed',
    'All 34 alternate scripts passed when entered as text. The six failures below occurred with transcribed audio. When the transcript loses evidence, the interviewer can ask for a step the candidate already covered. Enable transcript review for important practice sessions.'])
for f,label in tests[2:]:
    for d in load(f):
        typed=web.voice_answer(web.VoiceAnswer(question_id=d['id'],answer=d['script']))
        assert typed['follow_up']['text']==d['expected'] and len(typed['matched_checks'])==1
        actual=web.voice_answer(web.VoiceAnswer(question_id=d['id'],answer=d['transcript']))
        assert actual['matched_checks']==d['matched'] and actual['follow_up']['text']==d['actual']
        if d['passed']:continue
        report.extend([f"### {d['career']} · {d['id']}",d['question'],
           "**Spoken script**  \n"+d['script'],"**Recognized**  \n"+d['transcript'],
           "**Expected follow-up**  \n"+d['expected'],"**Actual follow-up**  \n"+d['actual'],
           'The question matched, but the system gave no credit for the step already covered.' if d['expected']==d['actual'] else 'The system missed the completed step and asked for it again.'])
report.extend(['## Browser example · Junior Data Analyst'])
for t in browser['audio'][1:]:
    report.extend([t['prompt']['text'],'**Recognized answer**  \n'+t['rawTranscript'],'**Feedback**  \n'+t['result']['feedback']])
report.append('[Browser history and full turns](browser.json) · [Question bank](Sampheas-510-Questions.md) · [Rotation and follow-up tests](../../tests/test_voice_rotation.py)')
(root/'test-report.md').write_text('\n\n'.join(report)+'\n',encoding='utf-8')
