import { useEffect, useRef, useState } from "react";
import { Check, ChevronLeft, ChevronRight, Copy, Download, LockKeyhole, RefreshCw, ThumbsDown, ThumbsUp, X } from "lucide-react";
import { Notice, request } from "./ui.jsx";
import "./learning.css";

const issues = {
  repeated: "Repeated a step I gave",
  wrong_credit: "Gave me credit I didn’t earn",
  missed_error: "Missed a mistake",
  irrelevant: "Unrelated advice",
  other: "Other",
};
const send = (url, data) => request("/api/learning/" + url, {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
});

export function RateFeedback({ receipt }) {
  const [rating, setRating] = useState("");
  const [issue, setIssue] = useState("");
  const [note, setNote] = useState("");
  const [consent, setConsent] = useState(false);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const panel = useRef(null);
  useEffect(() => {
    if (rating) panel.current?.scrollIntoView({block:"nearest"});
  }, [rating, saved, error]);

  function choose(next) {
    setError(""); setConsent(false); setIssue(""); setRating(next);
  }
  async function save(remove = false) {
    setBusy(true); setError("");
    try {
      if (remove) {
        await send("withdraw", receipt);
        setSaved(false); choose(""); setNote("");
      } else {
        await send("examples", { receipt, rating, issue, note, consent });
        setSaved(true); setNote("");
      }
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  return <div className="rate" ref={panel}>
    {saved ? <div className="rating-row" role="status">
      <Check size={16}/> Shared for review
      <button className="text-action" disabled={busy} onClick={() => save(true)}>Withdraw</button>
    </div> : <>
      <div className="rating-row" role="group" aria-label="Rate the feedback">
        <span>Was this feedback helpful?</span>
        <button className="vote" aria-pressed={rating==="helpful"} disabled={busy} onClick={() => choose("helpful")}><ThumbsUp size={14}/> Helpful</button>
        <button className="vote" aria-pressed={rating==="incorrect"} disabled={busy} onClick={() => choose("incorrect")}><ThumbsDown size={14}/> Incorrect</button>
      </div>
      {rating && <div className="share-form">
        {rating==="incorrect" && <select aria-label="Feedback issue" value={issue} onChange={e=>setIssue(e.target.value)}>
          <option value="">What went wrong? (optional)</option>
          {Object.entries(issues).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>}
        <textarea aria-label="Optional note" className="khmer" rows={2} maxLength={1000} placeholder="មតិបន្ថែម (មិនចាំបាច់) · Optional note" value={note} onChange={e=>setNote(e.target.value)}/>
        <label className="check-line"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/>
          <span>I agree to save this question, my answer, feedback, rating and note locally for review and possible Gemma training. I’ve left out personal details.</span></label>
        <div className="rating-row">
          <button className="button primary" onClick={()=>save()} disabled={!consent || busy}>{busy ? "Saving…" : "Share for review"}</button>
          <button className="text-action" onClick={()=>{choose("");setNote("");}} disabled={busy}>Cancel</button>
        </div>
      </div>}
    </>}
    {error && <Notice>{error}</Notice>}
  </div>;
}

const command = "docker compose exec -T web python -m sampheas_ai.learning";
const stages = ["pending", "approved", "rejected"];
const names = { pending:"Pending", approved:"Approved", rejected:"Rejected" };
export function feedbackSource(ex) {
  const location = ex.transport === "colab" ? "Colab T4" : ex.transport === "gpu" ? "Local GPU" :
    ex.transport === "cpu" ? "Docker CPU" : "";
  if (ex.grader !== "gemma") return location ? "Rules fallback · via " + location : ex.transport ? "Local rules" : "Rules only";
  return [ex.checkpoint?.adapter_sha256 ? "Fine-tuned Gemma + rules" : "Gemma + rules", location].filter(Boolean).join(" · ");
}

function ReviewCard({ row, onDecision, busy }) {
  const ex = row.original;
  const [candidate,setCandidate] = useState(row.candidate ?? ex.candidate);
  const [feedback,setFeedback] = useState(row.feedback ?? (row.rating==="helpful" ? ex.feedback : ""));
  const [checked,setChecked] = useState(false);
  const pending = row.state==="pending";
  const valid = checked && candidate.trim() && feedback.trim() && (row.rating==="helpful" || feedback.trim()!==ex.feedback.trim());
  return <article className="review-card">
    <div className="review-meta">
      <span>{ex.question_id} · {ex.category} · {feedbackSource(ex)}</span>
      <span>{row.submitted} UTC</span>
    </div>
    <h2 className="khmer" lang="km">{ex.question}</h2>
    <div className="review-pair">
      <section><h3>Candidate answer</h3><p className="khmer" lang="km">{ex.candidate}</p></section>
      <section><h3>Original feedback</h3><p className="khmer" lang="km">{ex.feedback}</p></section>
    </div>
    <div className={"review-note "+row.rating}>
      <strong>{row.rating==="incorrect" ? "Incorrect" : "Helpful"}{row.issue && " · "+issues[row.issue]}</strong>
      {row.note && <p className="khmer">{row.note}</p>}
    </div>
    <details className="review-reference"><summary>Reference answer and grader details</summary>
      <p className="khmer" lang="km">{ex.reference}</p>
      <p className="muted">{ex.family} · {ex.outcome} · {feedbackSource(ex)}</p>
      {ex.checkpoint && <p className="muted">{ex.checkpoint.model} · {ex.checkpoint.device} · Adapter {ex.checkpoint.adapter_sha256}</p>}
    </details>
    {pending ? <>
      <label className="edit-field">Answer for training
        <textarea className="khmer" rows={3} value={candidate} maxLength={5000} onChange={e=>{setCandidate(e.target.value);setChecked(false);}}/>
      </label>
      <label className="edit-field">Reviewed feedback
        <textarea className="khmer" rows={4} value={feedback} maxLength={6000} onChange={e=>{setFeedback(e.target.value);setChecked(false);}}
          placeholder="Write accurate Khmer feedback. Recognize what was said and suggest only what’s missing."/>
      </label>
      <label className="check-line"><input type="checkbox" checked={checked} onChange={e=>setChecked(e.target.checked)}/>
        I checked accuracy, removed personal details and verified this example is suitable for training.</label>
      <div className="review-actions">
        <button className="button secondary decline" disabled={busy} onClick={()=>onDecision("rejected")}><X size={15}/> Reject</button>
        <button className="button primary" disabled={busy || !valid} onClick={()=>onDecision("approved",{candidate,feedback,checked})}><Check size={16}/> Approve example</button>
      </div>
    </> : <>
      {row.state==="approved" && <div className="review-pair">
        <section><h3>Approved answer</h3><p className="khmer">{row.candidate}</p></section>
        <section><h3>Approved feedback</h3><p className="khmer">{row.feedback}</p></section>
      </div>}
      <button className="button secondary" disabled={busy} onClick={()=>onDecision("pending")}>Reopen for review</button>
    </>}
  </article>;
}

export function Review() {
  const [code,setCode]=useState("");
  const [data,setData]=useState(null);
  const [stage,setStage]=useState("pending");
  const [offset,setOffset]=useState(0);
  const [selected,setSelected]=useState(0);
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("");
  const [busy,setBusy]=useState(false);
  const [copied,setCopied]=useState(false);
  const card=useRef(null);
  const row=data?.items[selected];
  const headers={"X-Review-Code":code.trim()};
  function lock() { setData(null);setCode("");setError("");setNotice("");setSelected(0); }
  useEffect(()=>{
    if (!data) return;
    const id=setTimeout(lock, 10*60*1000);
    return ()=>clearTimeout(id);
  },[data,selected]);

  async function api(path,options={}) {
    const response=await fetch("/api/learning/review"+path,{...options,headers:{...headers,...options.headers},cache:"no-store"});
    if (!response.ok) {
      if (response.status===403) lock();
      const e=await response.json().catch(()=>({}));
      throw new Error(typeof e.detail==="string" ? e.detail : "Could not update the review queue.");
    }
    return response;
  }
  async function action(fn) {
    setError(""); setNotice(""); setBusy(true);
    try { await fn(); } catch(e) { setError(e.message); } finally { setBusy(false); }
  }
  async function load(next=stage,start=offset,index=0) {
    const result=await (await api("?state="+next+"&offset="+start)).json();
    if (!result.items.length && start>0) return load(next,Math.max(0,start-25));
    setData(result); setStage(next); setOffset(start);
    setSelected(Math.max(0, Math.min(index,result.items.length-1)));
  }
  function decide(state,fields={}) {
    action(async()=>{
      await api("/"+row.id,{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({state,version:row.version,...fields})});
      await load(stage,offset,selected);
      setNotice(state==="pending" ? "Returned to pending review." : names[state]+" example.");
    });
  }
  function download() {
    action(async()=>{
      const file=await (await api("/export")).blob();
      const url=URL.createObjectURL(file);
      const link=document.createElement("a");
      link.href=url; link.download="approved-khmer-feedback.json"; link.click();
      setTimeout(()=>URL.revokeObjectURL(url),10000);
      setNotice("Exported approved examples. No training has started.");
    });
  }
  if (!data) return <section className="review-gate">
    <LockKeyhole size={26}/><h1>Review feedback</h1>
    <p>Only the project owner can review shared examples. Run this command in the Docker project folder to get a one-hour code.</p>
    <div className="review-command"><code>{command}</code>
      <button type="button" className="text-action" aria-label="Copy command" onClick={async()=>{try{await navigator.clipboard.writeText(command);setCopied(true);}catch{setError("Select and copy the command above.");}}}>{copied ? <Check size={17}/> : <Copy size={17}/>}</button>
    </div>
    <form onSubmit={e=>{e.preventDefault();action(()=>load("pending",0));}}>
      <label className="edit-field">Reviewer code<input type="password" autoComplete="off" value={code} onChange={e=>setCode(e.target.value)}/></label>
      {error && <Notice>{error}</Notice>}
      <button className="button primary" disabled={busy || !code.trim()}>Open review queue</button>
    </form>
  </section>;
  return <section className="reviews">
    <header><div><h1>Review feedback</h1><p className="muted">Only approved examples enter the export. Training is a separate step.</p></div>
      <div className="review-actions">
        <button className="button secondary" disabled={busy} onClick={lock}><LockKeyhole size={14}/> Lock</button>
        <button className="button primary" disabled={busy || !data.counts.approved} onClick={download}><Download size={15}/> Export approved ({data.counts.approved})</button>
      </div>
    </header>
    <div className="stage-bar">
      {stages.map(s=><button key={s} disabled={busy} aria-pressed={s===stage} onClick={()=>action(()=>load(s,0))}>{names[s]} <span>{data.counts[s]}</span></button>)}
      <button className="refresh" aria-label="Refresh" disabled={busy} onClick={()=>action(()=>load())}><RefreshCw size={16}/></button>
    </div>
    {error && <Notice>{error}</Notice>}
    {notice && <p className="review-toast" role="status">{notice}</p>}
    {!row ? <div className="review-empty"><h2>No {stage} examples</h2><p>{stage==="pending" ? "Opted-in examples will appear here after a candidate selects Share for review." : "Decisions from the pending queue will appear here."}</p></div> :
      <div className="review-layout">
        <aside className="review-list">
          {data.items.map((r,i)=><button disabled={busy} className={i===selected?"chosen":""} key={r.id} onClick={()=>{setSelected(i);setNotice("");setError("");if(window.innerWidth<850) card.current?.scrollIntoView();}}>
            <strong className="khmer">{r.original.role}</strong>
            <span>{r.original.question_id} · {r.rating==="helpful"?"Helpful":"Incorrect"}</span>
          </button>)}
          {data.counts[stage]>25 && <div className="pagination">
            <button className="text-action" disabled={busy || !offset} aria-label="Previous page" onClick={()=>action(()=>load(stage,offset-25))}><ChevronLeft size={17}/></button>
            {offset+1}–{offset+data.items.length}
            <button className="text-action" disabled={busy || offset+25>=data.counts[stage]} aria-label="Next page" onClick={()=>action(()=>load(stage,offset+25))}><ChevronRight size={17}/></button>
          </div>}
        </aside>
        <div ref={card}><ReviewCard key={row.id+"-"+row.version} row={row} busy={busy} onDecision={decide}/></div>
      </div>}
  </section>;
}
