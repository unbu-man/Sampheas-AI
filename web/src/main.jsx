import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowRight, ArrowUp, AudioLines, ClipboardCheck, MessageSquare, MessagesSquare, RotateCcw, Settings,
} from "lucide-react";
import { Notice, request } from "./ui.jsx";
import { VoiceInterview } from "./voice.jsx";
import "./styles.css";
import { feedbackSource, RateFeedback, Review } from "./learning.jsx";

const modes = [
  { id: "practice", label: "Mock interview", icon: MessagesSquare },
  { id: "assistant", label: "Chatbot", icon: MessageSquare },
  { id: "voice", label: "Voice interview", icon: AudioLines },
  { id: "review", label: "Review", icon: ClipboardCheck },
];

const practiceOpening = {
  speaker: "assistant",
  text: "សួស្តី! តើអ្នកចង់ហាត់សម្ភាសន៍ការងារអ្វី? អ្នកអាចសរសេរឈ្មោះមុខតំណែង ឬផ្នែកការងារ។",
};
const practiceClosing = {
  speaker: "assistant",
  text: "អ្នកបានបញ្ចប់ការហាត់សម្ភាសន៍ហើយ។ អ្នកអាចអានមតិកែលម្អម្ដងទៀត ហើយយកចំណុចសំខាន់ៗទៅហាត់បន្ត។",
};
const careerQuestion = {
  speaker: "assistant",
  text: "សួស្តី! តើអ្នកកំពុងត្រៀមសម្ភាសន៍សម្រាប់មុខតំណែងអ្វី?",
};
const goalQuestion = {
  speaker: "assistant",
  text: "តើអ្នកចង់ហាត់ផ្នែកណាមុនគេ? អ្នកអាចជ្រើសប្រធានបទ ឬសរសេរសំណួរផ្ទាល់ខ្លួន។",
};
const starterLabels = {
  general: "Practice a general question",
  behavioral: "Practice a behavioral question",
  technical: "Practice a technical question",
};
const technicalFeedbackLabels = {
  matched: "ចម្លើយត្រូវនឹងចំណុចសំខាន់ៗ",
  partial: "ចម្លើយត្រឹមត្រូវមួយផ្នែក",
  correction: "ចំណុចបច្ចេកទេសដែលត្រូវកែ",
  unverified: "ត្រូវការព័ត៌មានបច្ចេកទេសបន្ថែម",
};
const practiceQuestionLabels = {
  general: "សំណួរទូទៅ",
  behavioral: "សំណួរអំពីបទពិសោធន៍",
  technical: "សំណួរបច្ចេកទេស",
};

function post(path, body) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function Sidebar({ mode, onNavigate }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-icon"><MessagesSquare size={22} aria-hidden="true" /></span>
        <span>Sampheas<span className="brand-ai"> AI</span></span>
      </div>
      <nav aria-label="Main navigation">
        {modes.map(({ id, label, icon: Icon }) => (
          <button key={id} type="button" className={mode === id ? "nav-item active" : "nav-item"}
            aria-current={mode === id ? "page" : undefined} onClick={() => onNavigate(id)}>
            <Icon size={17} aria-hidden="true" />{label}
          </button>
        ))}
      </nav>
    </aside>
  );
}

function Conversation({ messages, pending, active, actions, waiting = "Sampheas AI is replying…" }) {
  const transcript = useRef(null);

  useLayoutEffect(() => {
    if (active) transcript.current.scrollTop = transcript.current.scrollHeight;
  }, [active, messages.length, pending]);

  return (
    <div className="transcript" ref={transcript} role="log" aria-label="Conversation">
      {messages.map(({ speaker, text, label, sources, sampleAnswer, technicalOutcome, receipt }, index) => (
        <article key={index} className={speaker === "user" ? "message user-message" : "message assistant-message"}>
          <h2>{speaker === "user" ? "You" : label || "Sampheas AI"}</h2>
          <p className="khmer" lang="km">{text}</p>
          {sources?.length > 0 && (
            <details className="message-sources">
              <summary>Reference questions</summary>
              <ul>{sources.map((source) => <li key={source.id} className="khmer" lang="km">{source.question}</li>)}</ul>
            </details>
          )}
          {sampleAnswer && (
            <details className="message-sources" open={Boolean(technicalOutcome)}>
              <summary>{technicalOutcome ? "ចម្លើយយោង" : "Sample answer"}</summary>
              <p className="khmer" lang="km">{sampleAnswer}</p>
            </details>
          )}
          {receipt && <RateFeedback receipt={receipt} />}
        </article>
      ))}
      {actions}
      {pending && <p className="pending-message" role="status">{waiting}</p>}
    </div>
  );
}

function Composer({ id, label, placeholder, value, onChange, onSend, busy, limit }) {
  return (
    <form className="composer" onSubmit={(event) => { event.preventDefault(); onSend(); }}>
      <label htmlFor={id} className="sr-only">{label}</label>
      <textarea id={id} className="khmer" lang="km" rows={2} value={value} maxLength={limit}
        placeholder={placeholder} readOnly={busy} onChange={(event) => onChange(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            event.currentTarget.form.requestSubmit();
          }
        }} />
      <button type="submit" className="button primary send-button" disabled={busy || !value.trim()} aria-label={label === "Your question" ? "Send question" : "Send answer"}>
        <ArrowUp size={19} aria-hidden="true" />
      </button>
    </form>
  );
}

function Chatbot({ active }) {
  const [role, setRole] = useState(null);
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState([careerQuestion]);
  const [stage, setStage] = useState("career");
  const [pendingMessage, setPendingMessage] = useState("");
  const [error, setError] = useState("");
  const pending = Boolean(pendingMessage);
  const choosingCareer = stage === "career";

  function resetChat() {
    setStage("career");
    setMessages([careerQuestion]);
    setRole(null);
    setDraft("");
    setError("");
  }

  async function ask(text = draft) {
    const question = text.trim();
    if (!question || pending) return;
    setError("");
    setDraft(question);
    setPendingMessage(question);
    try {
      const userMessage = { speaker: "user", text: question };
      if (choosingCareer) {
        const reply = await post("/api/assistant/career", { text: question });
        const text = reply.role ? `${reply.message} ${goalQuestion.text}` : reply.message;
        setMessages((previous) => [...previous, userMessage, { speaker: "assistant", text }]);
        if (reply.role) {
          setRole(reply.role);
          setStage("goal");
        }
      } else {
        const reply = await post("/api/assistant/answer", { question, role_id: role?.id || null });
        setMessages((previous) => [...previous, userMessage, {
          speaker: "assistant", text: reply.answer, sources: reply.sources,
          label: reply.status === "generated" ? "Generated answer" :
            reply.status === "related" ? "Related sample · Guide" :
            reply.status === "answered" ? "Saved answer · Guide" : "Sampheas AI",
        }]);
        setStage("chat");
      }
      setDraft("");
    } catch (problem) {
      setError(problem.message);
    } finally {
      setPendingMessage("");
    }
  }

  const visibleMessages = pending ? [...messages, { speaker: "user", text: pendingMessage }] : messages;
  const suggestions = stage === "goal" && !pending && role?.starters?.length > 0 && (
    <div className="starter-prompts" aria-label={`Suggested prompts for ${role.label}`}>
      {role.starters.map(({ category, question }) => (
        <button type="button" key={category} onClick={() => void ask(question)}>
          {category === "technical" && role.id === "junior_data_analyst" ? "Review a SQL question" : starterLabels[category]}
          <ArrowRight size={15} aria-hidden="true" />
        </button>
      ))}
    </div>
  );
  return (
    <section className="conversation" aria-labelledby="chat-title">
      <header className="conversation-header">
        <h1 id="chat-title">Chatbot</h1>
        {messages.length > 1 && (
          <button className="button secondary" type="button" disabled={pending} onClick={resetChat}>
            <RotateCcw size={15} aria-hidden="true" /> New chat
          </button>
        )}
      </header>
      <Conversation active={active} pending={pending} messages={visibleMessages} actions={suggestions} />
      <div className="conversation-footer">
        {error && <Notice>{error}</Notice>}
        <Composer id="chat-question" label={choosingCareer ? "Your career" : "Your question"}
          placeholder={choosingCareer ? "សរសេរមុខតំណែងរបស់អ្នក…" : "សួរសំណួរអំពីការសម្ភាសន៍…"}
          value={draft} onChange={setDraft} onSend={ask} busy={pending} limit={1200} />
      </div>
    </section>
  );
}

function interviewQuestion(question) {
  return { speaker: "assistant", label: practiceQuestionLabels[question.category], text: question.question };
}

const companion = ["http://127.0.0.1:8765", "http://localhost:8765"].includes(window.location.origin)
  ? "http://127.0.0.1:8766" : "";

async function checkColab(origin) {
  const info = await request(origin + "/api/runtime", {
    signal: AbortSignal.timeout(3500), redirect: "error", cache: "no-store", credentials: "omit",
  }).catch(() => null);
  if (!info?.remote_interview || !info.colab_online || info.checkpoint?.device !== "Colab Tesla T4"
      || !info.checkpoint.adapter_sha256 || !info.checkpoint.model?.includes("gemma-4-E4B")) {
    throw new Error("Colab T4 is offline. Run python3 -m deploy.colab_demo or choose Local rules.");
  }
}

function Practice({ active }) {
  const [session, setSession] = useState(null);
  const [runtime, setRuntime] = useState(null);
  const [choice, setChoice] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [connected, setConnected] = useState(null);
  useEffect(() => {
    request("/api/runtime").then(setRuntime).catch(() => setRuntime({ interview: "rules" }));
  }, []);
  const localModel = !runtime?.remote_interview && runtime?.interview === "gemma_and_rules";
  const localDevice = runtime?.checkpoint?.device === "Docker CPU" ? "cpu" : "gpu";
  const mode = choice || (runtime?.remote_interview ? "colab" : localModel ? localDevice : "rules");
  const origin = mode === "colab" && !runtime?.remote_interview ? companion : "";
  const [position, setPosition] = useState(0);
  const [messages, setMessages] = useState([practiceOpening]);
  const [feedbackReady, setFeedbackReady] = useState(false);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const current = session?.questions[position];
  const finished = Boolean(session && !current);
  const last = position + 1 === session?.questions.length;
  useEffect(() => {
    if (!active || mode !== "colab" || finished || pending) return;
    let disposed = false;
    async function refresh() {
      const available = await checkColab(origin).then(() => true, () => false);
      if (!disposed) setConnected(available);
    }
    refresh();
    const timer = setInterval(refresh, 20000);
    window.addEventListener("focus", refresh);
    return () => {
      disposed = true;
      clearInterval(timer);
      window.removeEventListener("focus", refresh);
    };
  }, [active, mode, origin, finished, pending]);

  function next() {
    const nextQuestion = session.questions[position + 1];
    setMessages((previous) => [...previous, nextQuestion ? interviewQuestion(nextQuestion) : practiceClosing]);
    setPosition(position + 1);
    setFeedbackReady(false);
  }

  function reset() {
    setSession(null);
    setPosition(0);
    setMessages([practiceOpening]);
    setFeedbackReady(false);
    setDraft("");
    setError("");
  }

  async function submit() {
    const answer = draft.trim();
    if (!answer || finished || feedbackReady || pending) return;
    setPending(true);
    setError("");
    try {
      const userMessage = { speaker: "user", text: answer };
      if (session === null) {
        const reply = await post("/api/practice/start", { text: answer });
        const opening = [userMessage, { speaker: "assistant", text: reply.message }];
        if (reply.questions.length) {
          setSession(reply);
          opening.push(interviewQuestion(reply.questions[0]));
        }
        setMessages((previous) => [...previous, ...opening]);
      } else {
        const started = performance.now();
        if (mode === "colab") await checkColab(origin);
        const reply = await request(origin + "/api/practice/turn", {
          method: "POST", headers: { "Content-Type": "application/json" }, redirect: "error", credentials: "omit",
          body: JSON.stringify({ question_id: current.question_id, role_id: session.role_id, answer,
            allow_follow_up: false, feedback_mode: mode }),
        });
        const ms = Math.round(performance.now() - started);
        const duration = ms < 1000 ? ms + " ms" : (ms / 1000).toFixed(1) + " s";
        if (reply.status === "answer_needed") {
          setError(reply.feedback);
          return;
        }
        setMessages((previous) => [...previous, userMessage, {
          speaker: "assistant", label: [technicalFeedbackLabels[reply.technical_outcome] || "Feedback",
            feedbackSource({ grader: reply.feedback_source, transport: reply.feedback_transport, checkpoint: reply }),
            duration].join(" · "),
          text: reply.feedback, receipt: reply.review_receipt, sampleAnswer: reply.sample_answer, technicalOutcome: reply.technical_outcome,
        }]);
        setFeedbackReady(true);
      }
      setDraft("");
    } catch (problem) {
      setError(problem.message);
    } finally {
      setPending(false);
    }
  }

  const visibleMessages = pending ? [...messages, { speaker: "user", text: draft.trim() }] : messages;
  return (
    <section className="conversation" aria-labelledby="practice-title">
      <header className="conversation-header practice-header">
        <div>
          <h1 id="practice-title">Mock interview</h1>
          {session && <p className="muted">{finished ? "Interview complete" : `Question ${position + 1} of ${session.questions.length}`}</p>}
        </div>
        {messages.length > 1 && <button className="button secondary" type="button" onClick={reset} disabled={pending}>
          <RotateCcw size={15} aria-hidden="true" /> {finished ? "Practice again" : "Restart"}
        </button>}
        {!finished && <div className="feedback-settings">
          <span className="muted interview-status" role="status" data-online={mode === "colab" && connected === true}>
            {!runtime ? "Checking feedback mode…" : mode === "colab"
              ? connected === null ? "Checking AI interviewer…" : connected
                ? "AI interviewer connected · Gemma 4 E4B · NVIDIA T4"
                : "AI interviewer offline · Choose Local rules in Settings"
              : mode === "cpu" ? "Gemma runs locally in Docker. CPU feedback can take several minutes."
              : mode === "gpu" ? "Gemma runs on your GPU." : "Local rules · Answers stay on this device."}
          </span>
          <button type="button" className="button secondary settings-toggle" aria-expanded={settingsOpen}
            aria-controls="interview-settings" onClick={() => setSettingsOpen(open => !open)}>
            <Settings size={15} aria-hidden="true" /> Settings
          </button>
          <div className="interview-settings" id="interview-settings" hidden={!settingsOpen}>
            <label>Feedback
              <select aria-label="Feedback mode" value={mode} disabled={pending || !runtime}
                onChange={event => { setChoice(event.target.value); setConnected(null); setError(""); }}>
                <option value="rules">Local rules · Fast</option>
                {localModel && <option value={localDevice}>{localDevice === "cpu" ? "Gemma · Docker CPU" : "Gemma · Local GPU"}</option>}
                {(runtime?.remote_interview || companion) && <option value="colab">Gemma · Colab T4</option>}
              </select>
            </label>
            {mode === "colab" && <p className="muted"><strong>Privacy</strong> · Answers go to Colab T4. Use practice data only.</p>}
          </div>
        </div>}
      </header>
      <Conversation active={active} pending={pending} messages={visibleMessages}
        waiting={!session ? "Finding questions locally…" : mode === "colab" ? "Waiting for Colab T4…" :
          mode === "cpu" ? "Checking your answer with Gemma on the CPU…" : "Checking your answer locally…"} />
      {!finished && <div className="conversation-footer">
        {error && <Notice>{error}</Notice>}
        {feedbackReady ? (
          <div className="conversation-actions">
            <button type="button" className="button primary" onClick={next}>
              {last ? "Finish interview" : "Next question"}
              <ArrowRight size={16} aria-hidden="true" />
            </button>
          </div>
        ) : (
          <Composer id="practice-answer" label={session ? "Your answer" : "Your career"}
            placeholder={session ? "សរសេរចម្លើយរបស់អ្នក…" : "ឧ. ផ្នែកឃ្លាំង"}
            value={draft} onChange={setDraft} onSend={submit} busy={pending}
            limit={session ? session.max_answer_length : 1200} />
        )}
      </div>}
    </section>
  );
}

function App() {
  const [mode, setMode] = useState(() => {
    const requested = new URLSearchParams(window.location.search).get("mode");
    return modes.some((item) => item.id === requested) ? requested : "practice";
  });

  function navigate(next) {
    const url = new URL(window.location.href);
    url.searchParams.set("mode", next);
    window.history.replaceState(null, "", url);
    setMode(next);
  }

  return (
    <div className="app-shell">
      <Sidebar mode={mode} onNavigate={navigate} />
      <main className="page">
        <div hidden={mode !== "assistant"}><Chatbot active={mode === "assistant"} /></div>
        <div hidden={mode !== "practice"}><Practice active={mode === "practice"} /></div>
        {mode === "voice" && <VoiceInterview />}
        {mode === "review" && <Review />}
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
