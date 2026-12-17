import { useEffect, useRef, useState } from "react";
import { Headphones, MessageSquare, Mic, Phone, PhoneOff, Send, Square, Volume2 } from "lucide-react";
import { Notice, request } from "./ui.jsx";
import { captureVoice, playVoice } from "./voice-audio.js";

const SAVED_REVIEW_KEY = "sampheas.voice-review.v1";
const QUESTION_HISTORY = "sampheas.voice-questions.v1";
// Keep only presented question IDs. A tab can still rotate questions if
// browser storage is unavailable. No audio or answers go into this history.
const inMemoryHistory = new Map();
function readHistory() {
  try {
    const saved = JSON.parse(localStorage.getItem(QUESTION_HISTORY) || "{}");
    for (const [role, ids] of Object.entries(saved)) {
      if (Array.isArray(ids) && ids.every(id => typeof id === "string" && /^V3-[A-Z]+-\d+$/.test(id))) {
        inMemoryHistory.set(role, ids.slice(-30));
      }
    }
  } catch { /* storage may be disabled */ }
  return [...inMemoryHistory.values()].flat();
}
function rememberQuestion(role, id, reset) {
  const previous = reset ? [] : (inMemoryHistory.get(role) || []);
  const ids = [...new Set([...previous, id])];
  inMemoryHistory.set(role, ids);
  try {
    localStorage.setItem(QUESTION_HISTORY, JSON.stringify(Object.fromEntries(inMemoryHistory)));
  } catch { /* keep the in-memory rotation */ }
}
const phaseLabels = {
  opening: "Getting ready…",
  speaking: "Sampheas-AI is speaking",
  microphone: "Waiting for your microphone…",
  listening: "Your turn · Listening",
  transcribing: "Transcribing your answer…",
  editing: "Review your transcript",
  responding: "Preparing a reply…",
};
const reviewChecks = {
  meaning: {
    label: "Did the transcript capture what you meant?",
    options: ["Yes", "Partly", "No"],
  },
  followUp: {
    label: "Did the follow-up ask for a useful detail you hadn’t covered?",
    options: ["Yes, a useful new detail", "No, I already covered it", "No, it was off-topic"],
  },
};

function readSavedReview() {
  try {
    const review = JSON.parse(window.localStorage.getItem(SAVED_REVIEW_KEY));
    return Array.isArray(review) ? review : [];
  } catch {
    return [];
  }
}

function closeConversation(conversation) {
  if (!conversation) return;
  conversation.controller.abort();
  if (conversation.audio && conversation.audio.state !== "closed") {
    conversation.audio.close().catch(() => {});
  }
}

function Conversation({ config }) {
  const conversation = useRef(null);
  const stopListening = useRef(null);
  const [phase, setPhase] = useState("ready");
  const [soundDetected, setSoundDetected] = useState(false);
  const [microphones, setMicrophones] = useState([]);
  const [activeInput, setActiveInput] = useState("");
  const selectedInput = useRef("");
  const meter = useRef(null);
  const [originalOption, setOriginalOption] = useState("");
  const [current, setCurrent] = useState({ prompt: config.prompt });
  const [scenarioId, setScenarioId] = useState(config.career_prompt.id);
  const [reviewFirst, setReviewFirst] = useState(false);
  const [draft, setDraft] = useState("");
  const [turns, setTurns] = useState(readSavedReview);
  const [storageError, setStorageError] = useState("");
  const [copyStatus, setCopyStatus] = useState("");
  const [error, setError] = useState("");
  const [audioError, setAudioError] = useState("");
  const AudioContext = window.AudioContext ?? window.webkitAudioContext;
  const supportsVoice = Boolean(config.speech_ready && AudioContext && window.MediaRecorder
    && navigator.mediaDevices?.getUserMedia);

  useEffect(() => () => closeConversation(conversation.current), []);

  async function listInputs() {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const inputs = devices.filter(d => d.kind === "audioinput" && d.deviceId && d.deviceId !== "default");
      if (!inputs.some(d => d.deviceId === selectedInput.current)) selectedInput.current = "";
      setMicrophones(inputs);
    } catch {
      // Browsers can allow the default mic without revealing device names.
    }
  }

  useEffect(() => {
    if (!supportsVoice) return;
    void listInputs();
    navigator.mediaDevices.addEventListener?.("devicechange", listInputs);
    return () => navigator.mediaDevices.removeEventListener?.("devicechange", listInputs);
  }, [supportsVoice]);

  const inputPicker = supportsVoice && microphones.length > 0 && (
    <label className="field voice-scenario">
      <span>Microphone</span>
      <select defaultValue={selectedInput.current} onChange={e => { selectedInput.current = e.target.value; }}>
        <option value="">Browser default</option>
        {microphones.map(({deviceId, label}, i) =>
          <option key={deviceId} value={deviceId}>{label || `Microphone ${i+1}`}</option>)}
      </select>
    </label>
  );

  function end() {
    const hasTurns = conversation.current?.turns.length > 0;
    closeConversation(conversation.current);
    conversation.current = null;
    stopListening.current = null;
    if (!hasTurns) setTurns(readSavedReview());
    setPhase(hasTurns ? "complete" : "ready");
  }

  function saveTurn(call, turn, updates) {
    const index = turn.reviewIndex ?? (turn.firstAnswer === undefined ? 0 : 1);
    const review = [...call.turns];
    review[index] = { prompt: turn.prompt, ...review[index], ...updates };
    call.turns = review;
    saveReview(review);
  }

  function saveReview(review) {
    setTurns(review);
    try {
      window.localStorage.setItem(SAVED_REVIEW_KEY, JSON.stringify(review));
      setStorageError("");
    } catch {
      setStorageError("This browser couldn’t save the review. Keep this tab open to see your answers.");
    }
  }

  function rateTurn(index, check, value) {
    saveReview(turns.map((turn, position) => position === index
      ? { ...turn, ratings: { ...turn.ratings, [check]: value } }
      : turn));
    setCopyStatus("");
  }

  async function copyTestResults() {
    const lines = turns.flatMap(({ prompt, rawTranscript, result, ratings }, index) => [
      `Question ${index + 1}: ${prompt.text}`,
      `Original transcript: ${rawTranscript ?? "No voice transcript"}`,
      ...(rawTranscript === undefined ? [] : [`Captured my meaning: ${ratings?.meaning || "Not rated"}`]),
      ...(result?.follow_up ? [`Follow-up: ${result.follow_up.text}`, `Follow-up rating: ${ratings?.followUp || "Not rated"}`] : []),
      "",
    ]);
    try {
      await navigator.clipboard.writeText(lines.join("\n").trim());
      setCopyStatus("Test results copied.");
    } catch {
      setCopyStatus("Couldn’t copy automatically. You can select the review text and copy it.");
    }
  }

  function clearSavedReview() {
    try {
      window.localStorage.removeItem(SAVED_REVIEW_KEY);
      setTurns([]);
      setPhase("ready");
      setStorageError("");
      setCopyStatus("");
    } catch {
      setStorageError("This browser couldn’t clear the saved review.");
    }
  }

  async function speak(call, path, options) {
    if (!call.audio) return;
    setPhase("speaking");
    try {
      await playVoice(call.audio, path, options, call.controller.signal);
    } catch (problem) {
      if (!call.controller.signal.aborted) {
        setAudioError("The spoken reply could not play. You can read the question and feedback below.");
      }
    }
  }

  async function listen(call, turn) {
    const { signal } = call.controller;
    if (signal.aborted) return;
    setOriginalOption("");
    if (!call.audio) { setPhase("editing"); return; }
    setError("");
    setPhase("microphone");
    try {
      const audio = await captureVoice(call.audio, {
        signal,
        maxSeconds: config.max_seconds,
        deviceId: selectedInput.current,
        onListening: (stop, label) => {
          void listInputs();
          setActiveInput(label || "Microphone");
          stopListening.current = stop;
          setSoundDetected(false);
          setPhase("listening");
        },
        onSound: () => setSoundDetected(true),
        onLevel: value => { if (meter.current) meter.current.value = value; },
      });
      signal.throwIfAborted();
      setPhase("transcribing");
      const { transcript, raw_transcript: original } = await request(`/api/voice/transcribe?prompt_id=${encodeURIComponent(turn.prompt.id)}`, {
        method: "POST", body: audio, signal,
      });
      if (signal.aborted) return;
      saveTurn(call, turn, { rawTranscript: original ?? transcript });
      setOriginalOption(original || "");
      setDraft(transcript);
      if (original || call.review || turn.prompt.id === "career") setPhase("editing");
      else await respond(call, turn, transcript);
    } catch (problem) {
      if (signal.aborted) return;
      if (["NotFoundError","OverconstrainedError"].includes(problem.name)) {
        selectedInput.current = "";
        void listInputs();
        setError("That microphone is unavailable. Select another microphone and try again.");
      } else setError(problem.name === "NotAllowedError"
        ? "Microphone access was blocked. Allow it in your browser or type your reply."
        : problem.message || "The microphone could not start. Try again or type your reply.");
      setPhase("editing");
    }
  }

  async function askPracticeQuestion(call, index) {
    const q = call.questions[index - 1];
    if (!q) { end(); return; }
    const next = { index, reviewIndex: call.turns.length, role: call.role, category: q.category,
      prompt: { id: q.question_id, text: q.question } };
    call.questionId = q.question_id;
    rememberQuestion(q.role_id, q.question_id, call.resetHistory && index === 1);
    setCurrent(next);
    setDraft("");
    await speak(call, `/api/voice/prompts/${encodeURIComponent(q.question_id)}/audio`);
    await listen(call, next);
  }

  async function respond(call, turn, transcript) {
    if (!transcript.trim() || call.controller.signal.aborted) return;
    const { signal } = call.controller;
    const options = {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_id: call.questionId, answer: transcript, first_answer: turn.firstAnswer }),
      signal,
    };
    setError("");
    setPhase("responding");

    let result;
    try {
      if (turn.prompt.id === "career") {
        const session = await request("/api/practice/start", {
          ...options, body: JSON.stringify({ text: transcript, seen_ids: readHistory() }),
        });
        if (signal.aborted) return;
        if (!session.role_id || !session.questions.length) throw new Error(session.message);
        call.questions = session.questions;
        call.resetHistory = session.reset_history;
        call.role = config.role_labels[session.role_id];
        saveTurn(call, turn, { answer: transcript, role: call.role });
        await askPracticeQuestion(call, 1);
        return;
      }
      result = await request("/api/voice/answer", options);
      if (result.status === "answer_needed") throw new Error(result.feedback);
    } catch (problem) {
      if (!signal.aborted) {
        setError(problem.message);
        setPhase("editing");
      }
      return;
    }
    if (signal.aborted) return;

    saveTurn(call, turn, { answer: transcript, result });
    if (result.follow_up) {
      const next = { ...turn, reviewIndex: call.turns.length, prompt: result.follow_up, firstAnswer: transcript };
      setCurrent(next);
      setDraft("");
      await speak(call, "/api/voice/reply-audio", options);
      await listen(call, next);
      return;
    }
    await speak(call, "/api/voice/reply-audio", options);
    if (signal.aborted) return;
    if (call.questions) await askPracticeQuestion(call, turn.index + 1);
    else end();
  }

  async function start() {
    closeConversation(conversation.current);
    const opening = scenarioId === "career" ? config.career_prompt : config.scenarios.find(({ id }) => id === scenarioId);
    const call = { controller: new AbortController(), audio: null, review: reviewFirst, questionId: opening.id, turns: [] };
    conversation.current = call;
    const turn = { prompt: { id: opening.id, text: opening.text } };
    setPhase("opening");
    setTurns([]);
    setCurrent(turn);
    setDraft("");
    setStorageError("");
    setCopyStatus("");
    setError("");
    setAudioError("");

    if (supportsVoice) {
      try {
        call.audio = new AudioContext();
        await call.audio.resume();
      } catch {
        if (call.controller.signal.aborted) return;
        setAudioError("Voice could not start. You can type your answers in this tab.");
        if (call.audio?.state !== "closed") call.audio?.close().catch(() => {});
        call.audio = null;
      }
    }

    if (call.controller.signal.aborted) return;
    await speak(call, `/api/voice/prompts/${encodeURIComponent(turn.prompt.id)}/audio`);
    await listen(call, turn);
  }

  const inConversation = phase !== "ready" && phase !== "complete";
  const reviewing = !inConversation && turns.length > 0;

  return (
    <div className="voice-conversation">
      {inConversation ? (
        <section className="interview-card voice-card" aria-label="Khmer voice conversation">
          <div className="question-meta">
            <span className="category-chip">{current.role || (scenarioId === "career" ? "Choose your career" : "Junior Data Analyst")}</span>
            <span>{current.index ? `${current.index} of ${conversation.current.questions.length} · ${current.firstAnswer ? "Follow-up" : current.category}` :
              scenarioId === "career" ? "Say the job title in Khmer" :
              current.firstAnswer === undefined ? "First question" : "Follow-up"}</span>
          </div>
          <div className={`voice-status ${phase === "listening" ? "voice-listening" : ""}`} role="status">
            {phase === "listening" ? <Mic size={19} aria-hidden="true" /> : <Volume2 size={19} aria-hidden="true" />}
            {phase === "listening" && soundDetected ? "Sound detected · Recording" : phaseLabels[phase]}
          </div>
          {phase === "listening" && (
            <div className="voice-input-check">
              <span>{activeInput}</span>
              <meter ref={meter} aria-label="Microphone level" min="0" max="100" />
              <span>{soundDetected
                ? "Pause when you finish. Your answer will be transcribed automatically."
                : "Speak now. If the meter stays flat, check your microphone."}</span>
            </div>
          )}
          <h2 className="question-text khmer" lang="km">{current.prompt.text}</h2>
          {audioError && <Notice>{audioError}</Notice>}
          {error && <Notice>{error}</Notice>}
          {phase === "editing" && (
            <form onSubmit={(event) => {
              event.preventDefault();
              void respond(conversation.current, current, draft);
            }}>
              {originalOption && (
                <div className="voice-suggestion">
                  {current.prompt.id === "career" && originalOption.includes("ស្រុក") && draft.includes("ស្តុក")
                    ? <p lang="km" className="khmer">តើអ្នកចង់និយាយថា «ស្តុក» ឬ «ស្រុក»? សូមបញ្ជាក់មុខតំណែងនេះ បើអ្នកចង់ធ្វើការផ្នែកស្តុក។</p>
                    : <p>Some words sounded similar. Check the suggested transcript before sending.</p>}
                  <p className="khmer" lang="km">{originalOption}</p>
                  <button type="button" className="button secondary"
                    onClick={() => { setDraft(originalOption); setOriginalOption(""); }}>Use original transcript</button>
                </div>
              )}
              <label className="answer-label" htmlFor="voice-transcript">{originalOption ? "Suggested transcript" : "Your transcript"}</label>
              <textarea
                className="answer-input khmer" id="voice-transcript" lang="km" rows={4}
                maxLength={config.max_answer_length} value={draft}
                placeholder={current.prompt.id === "career" ? "ឧទាហរណ៍៖ បុគ្គលិកឃ្លាំង" : "ពិនិត្យ និងកែសម្រួលអត្ថបទនៅទីនេះ…"}
                onChange={(event) => setDraft(event.target.value)}
              />
              <div className="voice-actions">
                {conversation.current?.audio && inputPicker}
                {conversation.current?.audio && <button className="button secondary" type="button"
                  onClick={() => void listen(conversation.current, current)}>
                  <Mic size={17} aria-hidden="true" />Try microphone again
                </button>}
                <button className="button primary" type="submit" disabled={!draft.trim()}>
                  <Send size={16} aria-hidden="true" />{current.prompt.id === "career" ? "Confirm career" : "Send answer"}
                </button>
              </div>
            </form>
          )}
          <div className="voice-actions">
            {phase === "listening" && (
              <button className="button secondary" type="button" onClick={() => stopListening.current?.()}>
                <Square size={15} aria-hidden="true" />{soundDetected ? "Done speaking" : "Check microphone"}
              </button>
            )}
            <button className="button stop-recording" type="button" onClick={end}>
              <PhoneOff size={16} aria-hidden="true" />End conversation
            </button>
          </div>
        </section>
      ) : (
        <section className="interview-card voice-start" aria-label="Start the Khmer voice interview">
          <span className="voice-start-icon"><Headphones size={25} aria-hidden="true" /></span>
          <div>
            <h2>{reviewing ? "Conversation ended" : "Khmer voice interview"}</h2>
            <p className="muted">{scenarioId === "career"
              ? "Say your career, then answer up to four questions. You may hear one follow-up per answer. This browser remembers which questions you’ve heard until you finish all 30 for that career."
              : "Junior Data Analyst · A technical question, a follow-up when needed, and feedback in Khmer."}</p>
          </div>
          <label className="field voice-scenario">
            <span>Interview scenario</span>
            <select value={scenarioId} onChange={(event) => setScenarioId(event.target.value)}>
              <option value="career">Full interview · {Object.keys(config.role_labels).length} careers</option>
              {config.scenarios.map(({ id, label }) => <option key={id} value={id}>{label}</option>)}
            </select>
          </label>
          {inputPicker}
          {!supportsVoice && <Notice>Voice is unavailable in this browser or local setup. You can type your answers.</Notice>}
          {supportsVoice && (
            <label className="voice-review-option">
              <input type="checkbox" checked={reviewFirst} onChange={(event) => setReviewFirst(event.target.checked)} />
              Review transcripts before replying
            </label>
          )}
          <button className="button primary" type="button" onClick={() => void start()}>
            <Phone size={17} aria-hidden="true" />{supportsVoice ? "Start conversation" : "Start with text"}
          </button>
        </section>
      )}

      {turns.length > 0 && (
        <section className="interview-card voice-review" aria-label="Voice interview review">
          <h2>{reviewing ? "Interview review" : "Conversation so far"}</h2>
          {storageError ? <Notice>{storageError}</Notice> : <p className="muted">Saved in this browser.</p>}
          {turns.map(({ prompt, rawTranscript, answer, result, ratings, role }, index) => (
            <article key={`${index}-${prompt.id}`}>
              <h3 className="question-text khmer" lang="km">{prompt.text}</h3>
              {role && <p className="answer-label">{role}</p>}
              {rawTranscript !== undefined && (
                <>
                  <p className="answer-label">Original transcript</p>
                  <p className="khmer sample-text" lang="km">{rawTranscript}</p>
                </>
              )}
              {answer !== undefined && answer !== rawTranscript && (
                <>
                  <p className="answer-label">Your answer</p>
                  <p className="khmer sample-text" lang="km">{answer}</p>
                </>
              )}
              {result && (
                <div className={`feedback-panel ${result.status === "needs_correction" ? "feedback-correction" : ""}`}>
                  <h3><MessageSquare size={18} aria-hidden="true" /> Your feedback</h3>
                  <p className="khmer" lang="km">{result.feedback}</p>
                </div>
              )}
              {reviewing && (
                <div className="voice-ratings">
                  {rawTranscript !== undefined && <ReviewCheck type="meaning" value={ratings?.meaning}
                    onChange={(value) => rateTurn(index, "meaning", value)} />}
                  {result?.follow_up && <ReviewCheck type="followUp" value={ratings?.followUp}
                    onChange={(value) => rateTurn(index, "followUp", value)} />}
                </div>
              )}
            </article>
          ))}
          {reviewing && (
            <div className="voice-actions">
              {turns.some(({ rawTranscript }) => rawTranscript !== undefined) && (
                <button className="button secondary" type="button" onClick={() => void copyTestResults()}>
                  Copy test results
                </button>
              )}
              <button className="button secondary" type="button" onClick={clearSavedReview}>Clear saved review</button>
            </div>
          )}
          {copyStatus && <p className="muted" role="status">{copyStatus}</p>}
        </section>
      )}
    </div>
  );
}

function ReviewCheck({ type, value = "", onChange }) {
  const { label, options } = reviewChecks[type];
  return (
    <label className="field">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Not rated</option>
        {options.map((option) => <option key={option}>{option}</option>)}
      </select>
    </label>
  );
}

export function VoiceInterview() {
  const [config, setConfig] = useState(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    request("/api/voice/session", { signal: controller.signal }).then(setConfig).catch((problem) => {
      if (!controller.signal.aborted) setError(problem.message);
    });
    return () => controller.abort();
  }, [retry]);

  if (error) {
    return (
      <section className="interview-card load-state">
        <Notice>{error}</Notice>
        <button className="button secondary" onClick={() => { setError(""); setRetry(retry + 1); }}>Try again</button>
      </section>
    );
  }
  if (!config) return <p className="load-state muted" role="status">Loading the Khmer voice interview…</p>;
  return <Conversation config={config} />;
}
