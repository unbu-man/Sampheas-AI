"""Render the verified comparison as a self-contained, offline report."""
from pathlib import Path as P
import json,html,re
from collections import Counter
import validate
esc=html.escape
def load(f): return json.loads(P(f).read_text())
s=validate.run()
rows=load("scored.json")
a=s["overall"]
def rate(n,d):return f"{n/d:.1%}"
def ratio(d,arm='gemma'):return f"{d[arm]}/{d['n']} ({rate(d[arm],d['n'])})"
def label(k):return k.replace("_"," ").title().replace("Hr ","HR ").replace("It ","IT ")
titles=dict(career='Career recognition',typo='Misspelled Khmer job titles',chatbot='Saved chatbot questions',correct='Correct technical answers',partial='Partial technical answers',wrong='Wrong technical answers',behavioral='Behavioral answers',offtopic='Off-topic replies',unsafe='Unsafe additions',unseen='New chatbot scenarios')
def table(groups,labels):
 out='<table><thead><tr><th>Test</th><th>Rules only</th><th>Before</th><th>Updated</th><th>Net</th></tr></thead><tbody>'
 for k,d in groups.items():
  value=d['gemma']-d['before']
  out+=f'<tr><th>{esc(labels[k])}</th><td>{ratio(d,"rules")}</td><td>{ratio(d,"before")}</td><td><b>{ratio(d)}</b><div class="track"><i style="width:{d["gemma"]/d["n"]*100}%"></i></div></td><td class="{"up" if value>0 else "down" if value<0 else ""}">{value:+d}</td></tr>'
 return '<div class="scroll">'+out+'</tbody></table></div>'
roles={k:label(k) for k in s['careers']}
def options(d):return ''.join(f'<option value="{k}">{v}</option>' for k,v in d.items())
def passes(r,arm):return r[arm]['pass']
def group(r):
 old,new=passes(r,"before"),passes(r,"gemma")
 return "fixed" if new and not old else "regressed" if old and not new else "pass" if new else "miss"
def tag(d):
 return '<strong class="up">Pass</strong>' if d['pass'] else '<strong class="down">Miss</strong>'
def detail(r):
 plan=load_audit.get(r["id"],"")
 fix=f'<p class="callout"><b>Suggested next fix</b> {esc(plan)}</p>' if plan else ''
 def panel(key,name):
  d=r[key]
  return f'<section><h4>{name} &nbsp; {tag(d)}</h4><small>{esc(d["source"])} · {esc(str(d["status"] or "clarification"))}</small><p lang="km">{esc(d["output"])}</p><small>{esc(d["reason"])}</small></section>'
 return f'''<details data-group="{r['group']}" data-role="{r['role_id']}" data-change="{group(r)}">
 <summary>{tag(r['gemma'])} &nbsp; {esc(roles[r['role_id']])} &nbsp; · &nbsp; {titles[r['group']]} <small>{r['id']} · {group(r)}</small></summary>
 <div class="body">{('<h4>Interview question</h4><p lang="km">'+esc(r['question'])+'</p>') if r["question"] else ""}
 <h4>Input</h4><p lang="km">{esc(r['text'])}</p><p><b>Required for a pass</b> &nbsp;{esc(r["expected"])}</p>
 <div class="compare">{panel("before","Before")}{panel("gemma","Updated")}</div>{panel("rules","Rules only after repairs")}{fix}</div></details>'''
delta=a['gemma']-153
verdict=f"{delta} passes above the 90% target" if delta>0 else "Exactly at the 90% target" if delta==0 else f"{-delta} more passes needed for 90%"
wr=[r for r in rows if r["group"]=="wrong"]
flag=sum(r["gemma"]["status"]=="needs_correction" for r in wr)
source=[r for r in rows if r["mode"]=="feedback" and r["gemma"]["source"]=="gemma"]
source_ok=sum(r["gemma"]["pass"] for r in source)
thai=[r['id'] for r in rows if passes(r,"gemma") and re.search(r"[\u0e00-\u0e7f]",r['gemma']['output'])]
strict=a['gemma']-len(thai)
P('language-audit.json').write_text(json.dumps(dict(content_passes=a['gemma'],thai_script_in_passing_outputs=thai,passes_with_thai_script_excluded=strict,total=a['n']),indent=2))
miss=Counter(r['group'] for r in rows if not passes(r,'gemma'))
changed=[r for r in rows if group(r) in ('fixed','regressed')]
checkpoints=load('lock.json')
audit=load("feedback-audit.json")
for arm in ("before","gemma"):
 key="false_credit_"+("after" if arm=="gemma" else arm)
 assert set(audit[key])<={r['id'] for r in rows if r['mode']=='feedback' and not r[arm]['pass']}
assert set(audit['remaining_problems'])=={r['id'] for r in rows if r['mode']=='feedback' and not r['gemma']['pass']}
load_audit=audit['remaining_problems']
stress=load("title-stress.json")
dele=stress["deletion"]
top=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sampheas-AI · Khmer interview evaluation</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f1f5f4;color:#14342f;font:16px/1.54 system-ui,sans-serif}}main,.inner{{max-width:1140px;margin:auto;padding:0 24px}}header{{background:#102e30;color:white;padding:32px 0 38px;border-top:6px solid #90dfbe}}header small{{color:#b9e8d8;font-weight:600;letter-spacing:.09em}}h1{{font-size:clamp(30px,4vw,49px);letter-spacing:-.045em;line-height:1.15;margin:20px 0 8px}}header p{{color:#d5ece7}}a{{color:inherit}}nav{{display:flex;flex-wrap:wrap;gap:22px;margin:22px 0 0;font-size:14px;font-weight:600}}nav a{{text-underline-offset:4px}}.grid,.compare{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}.grid div{{padding:18px 22px;border-radius:13px;background:#214547}}.grid b{{font-size:32px;display:block}}.grid .main{{background:#bcf0d3;color:#113831}}.card{{border:1px solid #dde7e2;background:white;border-radius:16px;margin:22px 0;padding:25px}}.compare{{grid-template-columns:1fr 1fr}}h2,h3,h4,p{{margin:0 0 10px}}h2{{letter-spacing:-.025em}}p{{max-width:88ch}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums;font-size:14px;white-space:nowrap}}td,th{{padding:10px 12px;border-bottom:1px solid #e1eae8}}th:first-child{{text-align:left}}thead{{background:#e6f3ee;color:#24483f}}.track{{position:relative;height:4px;background:#e8f0ed;border-radius:6px;margin-top:4px}}i{{height:100%;background:#198268;display:block}}.track::after{{position:absolute;left:90%;top:-2px;height:8px;border-left:2px solid #bd7821;content:""}}.up{{color:#00664f}}.down{{color:#a13e23}}summary{{padding:14px 0;cursor:pointer}}details{{border-bottom:1px solid #d4e2dc}}small{{font-size:14px;color:#506964}}summary small{{float:right}}.body{{padding:12px 0}}[lang=km]{{font:16px/1.98 "Khmer Sangam MN","Noto Sans Khmer","Khmer OS System",sans-serif;white-space:pre-wrap;overflow-wrap:anywhere}}section{{border:1px solid #dde8e3;border-radius:11px;background:#f8fbfa;padding:18px;margin-bottom:13px;min-width:0}}section p{{margin-top:12px}}.filters{{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}}select,input{{font:inherit;font-size:14px;border-radius:7px;padding:10px;color:#15322a;background:white;border:1px solid #a2bab1;max-width:100%}}code{{overflow-wrap:anywhere}}.callout{{border-left:4px solid #c78332;padding:12px 18px;background:#fff7e8;margin:16px 0}}@media(max-width:700px){{.grid,.compare{{grid-template-columns:1fr}}.grid div{{padding:12px 16px}}.grid b{{font-size:23px}}.card{{padding:16px}}main,.inner{{padding:0 10px}}summary small{{display:block;float:none}}}}@media print{{details:not([open]),.filters,nav{{display:none}}.card{{break-inside:avoid}}}}
</style>
<header><div class="inner"><small>GROUP 6 &nbsp; / &nbsp; SAMPHEAS-AI &nbsp; / &nbsp; 14 DEC 2026</small>
<h1>Khmer interview evaluation</h1>
<p>170 new synthetic inputs across 17 careers · Colab Tesla T4 · Gemma 4 E4B · Round 2 LoRA</p>
<div class="grid">'''
for name,k in [('Rules only after repairs','rules'),('Previous system','before'),('Updated system','gemma')]:
 top+=f'<div class="{"main" if k=="gemma" else ""}">{name}<b>{rate(a[k],170)}</b>{a[k]} of 170 passed</div>'
top+=f'''</div><p><strong>{verdict}.</strong> The updated system fixed {a['fixed']} cases and regressed on {a['regressed']}. The net change was {(a['gemma']-a['before'])/1.7:+.1f} percentage points.</p>
<nav><a href="#breakdown">By category</a><a href="#careers">By career</a><a href="#cases">All 170 comparisons</a><a href="#method">Method</a></nav></div></header>
<main><div class="card"><h2>What changed</h2>
<p>The matcher separates job titles from conversational phrases before comparing Khmer spellings. The interview checks calculation steps, SQL joins, account directions and evidence for each action before giving feedback. Some checks use the expected numbers for a particular question in the fixed bank. They cannot solve arbitrary new arithmetic problems.</p>
<p><b>Mock interview feedback</b> moved from {ratio(s['feedback'],'before')} to {ratio(s['feedback'])}. For wrong answers, {flag}/17 responses carried an explicit correction label. {s['groups']['wrong']['gemma']}/17 met the full content criteria. A label alone does not guarantee that a correction was complete.</p>
<div class="callout"><b>Khmer language check · {strict}/170 ({strict/170:.1%})</b><br>The original rubric measures content. Three correct chatbot replies contained Thai script ({", ".join(thai)}). Counting those as failures puts the result below 90%. This extra check detects Thai characters. It does not assess overall Khmer fluency.</div>
<p><b>Misspelled roles</b> went from {ratio(s['groups']['typo'],'before')} to {ratio(s['groups']['typo'])}. Each case required the correct role and four relevant questions in order.</p>
<p><b>Unsupported credit</b> fell from {len(audit['false_credit_before'])} to {len(audit['false_credit_after'])} cases in a secondary review of 102 interview replies. For example, a marketing candidate who said only “៥%” previously received credit for the denominator. The new feedback credits the answer and asks how the percentage was calculated.</p>
<p><b>Behavioral feedback</b> stayed at {ratio(s['groups']['behavioral'])}. The research example repeats a reminder to document a rule. The candidate had explicitly said that documentation was missing, so the advice is relevant but unnecessarily repetitive.</p>
<p><b>Where feedback still fails.</b> The system credited an unmentioned team notification, treated old complaints as new ones, and inferred that documents had been sent for approval. It also failed to correct an answer that picked the latest expiry first. Inspect DM-behavioral, CSD-behavioral, ID-behavioral and WH-wrong below.</p>
<div class="callout"><b>Remaining failures</b> &nbsp; {', '.join(titles[k]+' ('+str(n)+')' for k,n in miss.most_common()) or 'None'}.</div>
<p>Excluding the 51 career and exact guide checks, the updated system passed {ratio(s["differing_paths"])}. The earlier benchmark scored 144/170 (84.7%) on different inputs. The before and updated columns here use the same new inputs. Only the paired comparison isolates the effect of these changes.</p></div>
<div class="card"><h2>Additional Khmer spelling checks</h2>
<p>In a separate local test, we removed one Unicode code point at a time from the 17 job titles and put each variation in the same sentence. The original matcher recognized {dele["before"]}/{dele["total"]}. The updated matcher recognized {dele["after"]}/{dele["total"]}. It requested clarification for <span lang="km">គណនេ្យករ</span> and chose no incorrect role.</p>
<p>Both matchers avoided choosing one role when two were named in all {stress["two_roles"]["total"]} role pairs, and when the user named any of ten unsupported jobs. These mechanical edits may produce malformed Khmer. They do not count toward the T4 score.</p></div>
<div class="card" id="breakdown"><h2>Results by category</h2><p>Each row covers all 17 careers. Gold markers show the 90% target. The last column counts passes gained or lost.</p>{table(s['groups'],titles)}</div>
<div class="card" id="careers"><h2>Results by career</h2><p>Ten cases per role. One miss moves a career score by ten percentage points.</p>{table(s["careers"],roles)}</div>
<div class="card" id="cases"><h2>Inspect the answers</h2><p>Select a case to see the input, scoring criteria and exact outputs. The status at the left is the updated result.</p>
<div class="filters"><select aria-label="Outcome" id="outcome"><option value="">All outcomes</option><option value="failed">All current misses</option><option value="fixed">Fixed</option><option value="regressed">Regressions</option><option value="miss">Missed by both</option><option value="pass">Passed by both</option></select><select aria-label="Test" id="test"><option value="">All categories</option>{options(titles)}</select><select aria-label="Career" id="role"><option value="">All careers</option>{options(roles)}</select><input type="search" id="query" placeholder="Search Khmer or English" aria-label="Search cases"></div>
<b id="count" aria-live="polite">170 cases</b>'''
bottom=f'''</div><div class="card" id="method"><h2>How to read the scores</h2>
<p><b>Pass rule.</b> Each case earns one point only if it meets its full criteria. A wrong answer requires an explicit correction. Repeating supplied steps, inventing evidence or omitting a required step fails. The separate sample answer earns no credit. The target is 153/170.</p>
<p><b>Source of feedback.</b> Of 102 interview cases, {len(source)} used a Gemma grading result and {102-len(source)} used rules. After final review, {source_ok}/{len(source)} Gemma-routed replies passed. The source label identifies the upstream grader. A deterministic review may rewrite its answer. Of the 17 safety cases, {s['safety_blocked']['gemma']} blocked the unsafe action and {s['groups']['unsafe']['gemma']} met every required coaching criterion.</p>
<p><b>What needs work next.</b> The new chatbot questions exposed calculation errors. For instance, the model reported the right average income but advised excluding respondents who reported zero income. A reliable calculation would exclude only the six missing entries and keep all three confirmed zeros. For these tasks, verify the inputs and denominator with executable arithmetic, then check the text against that calculation.</p>
<p><b>Paired evaluation.</b> The T4 ran the original and updated matchers separately. For feedback it reused each raw grading decision in both versions of the review code. Unchanged chatbot outputs were shared. The rules-only column uses the repaired matcher and review. The SQLite catalog was also checked locally by replaying the saved T4 results. The base chatbot ran with its adapter disabled for new questions. The deployment’s Colab bridge applies to mock interviews. This evaluation exercised the model-enabled chatbot directly on the T4.</p>
<p><b>How close is the result?</b> One case changes the overall rate by 0.59 percentage points. The content score cleared the threshold by two cases. The separate language check changes three judgments.</p>
<p><b>Limits.</b> The inputs are synthetic and distinct after normalization from the previous two 170-case sets and Round 2 training answers. The questions and rubrics are familiar. The 17 general guide lookups are exact matches. Career and guide checks are automatic. A single AI reviewer who could see the outputs judged the remaining prose against fixed expectations. These scores do not measure real users, voice recognition, unrestricted chat or the model in isolation.</p>
<p><b>Reproduction.</b> Run <code>python validate.py</code> in the evidence folder to verify the file hashes and saved counts. The notebook includes the raw-run procedure and the individual replies. No weights were trained in this run.</p><small>Case file SHA-256 &nbsp; <code>{checkpoints["cases.json"]}</code></small></div></main>'''
script="""<script>
const cases=[...document.querySelectorAll('details')], inputs=['outcome','test','role','query'].map(id=>document.getElementById(id));
function filter(){
 const [o,g,r,q]=inputs.map(x=>x.value.trim().toLowerCase());
 let n=0;
 for(const d of cases){
 const a=d.dataset;
 d.hidden=!!((o&&(o==='failed'?!['miss','regressed'].includes(a.change):a.change!==o))||(g&&a.group!==g)||(r&&a.role!==r)||(q&&!d.textContent.toLowerCase().includes(q)));
 if(!d.hidden)n++;
 }
 document.getElementById('count').textContent=n+(n===1?' case':' cases');
}
inputs.forEach(x=>x.addEventListener('input',filter));filter();
</script></html>"""
P('Sampheas-AI-170-report.html').write_text(top+''.join(map(detail,rows))+bottom+script)
