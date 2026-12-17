"""Local speech and adaptive Khmer interviews for junior data analysts."""

import io
import json
import logging
import shutil
import subprocess
import unicodedata
import wave
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path
from threading import Lock

from sampheas_ai import krama
from sampheas_ai.feedback import clauses, excerpt, find_match


QUESTION_ID = "DA-006"
OPENING_LINES = (
    "ក្នុងតារាងមួយ មានតម្លៃលក់ខ្លះនៅទទេ។",
    "តើអ្នកនឹងដោះស្រាយបែបណា?",
)
SCENARIOS = {
    QUESTION_ID: ("Missing sales values", OPENING_LINES),
    "DA-008": ("Duplicate order rows", (
        "លេខបញ្ជាទិញដូចគ្នា មាននៅច្រើនជួរក្នុងតារាងលក់។",
        "តើអ្នកនឹងពិនិត្យអ្វី មុនលុបជួរទាំងនោះ?",
    )),
    "DA-009": ("Investigating a sales drop", (
        "ការលក់ខែនេះតិចជាងខែមុន។",
        "តើអ្នកនឹងចាប់ផ្តើមស្វែងរកមូលហេតុដោយរបៀបណា?",
    )),
}
MAX_SECONDS = 30
MAX_AUDIO_BYTES = 4 * 1024 * 1024
SAMPLE_RATE = krama.SAMPLE_RATE
MODEL_DIR = Path(__file__).resolve().parents[1] / ".voice-models"
KRAMA_DIR = MODEL_DIR / "krama"
WHISPER_MODEL = MODEL_DIR / "ggml-base-khmer-q5_1.bin"
TTS_MODEL = MODEL_DIR / "khmer_tts_v3.onnx"
TTS_METADATA = MODEL_DIR / "tts_meta.json"

FOLLOW_UPS = {
    "check_source": "តើអ្នកនឹងផ្ទៀងផ្ទាត់តម្លៃលក់ដែលខ្វះជាមួយប្រភពណា?",
    "measure_missing": "មុនសរុបការលក់ តើអ្នកនឹងដឹងដោយរបៀបណាថាតម្លៃលក់ខ្វះប៉ុន្មានជួរ?",
    "report_missing": "បើនៅតែរកតម្លៃខ្លះមិនឃើញ តើអ្នកនឹងប្រាប់អ្នកអានរបាយការណ៍អំពីចំណុចនេះយ៉ាងដូចម្តេច?",
    "check_pattern": "តើអ្នកនឹងពិនិត្យយ៉ាងដូចម្តេចថាតម្លៃលក់ខ្វះច្រើននៅថ្ងៃ ឬសាខាណាមួយ?",
    "compare_branches": "បើតម្លៃលក់ខ្វះភាគច្រើននៅសាខាតែមួយ តើវាអាចប៉ះពាល់ដល់ការប្រៀបធៀបរវាងសាខាយ៉ាងដូចម្តេច?",
    "row_grain": "តើជួរមួយក្នុងតារាងនេះអាចតំណាងឱ្យអ្វីខ្លះ បើការបញ្ជាទិញមួយមានទំនិញច្រើនមុខ?",
    "verify_duplicate": "តើអ្នកនឹងផ្ទៀងផ្ទាត់អ្វីខ្លះ ដើម្បីប្រាកដថាជួរពីរពិតជាស្ទួន?",
    "audit_duplicates": "ក្រោយដកជួរស្ទួនចេញ តើអ្នកនឹងពិនិត្យដូចម្តេចថាតួលេខលក់នៅតែត្រឹមត្រូវ?",
    "comparable_period": "មុនប្រៀបធៀបការលក់ខែទាំងពីរ តើអ្នកនឹងពិនិត្យអ្វីខ្លះលើទិន្នន័យ?",
    "segment_and_check": "តើអ្នកនឹងបំបែកតួលេខលក់តាមអ្វី ដើម្បីដឹងថាការធ្លាក់ចុះកើតនៅផ្នែកណា?",
    "test_sales_cause": "បើការលក់ធ្លាក់ខ្លាំងតែលើផលិតផលមួយ តើអ្នកនឹងផ្ទៀងផ្ទាត់មូលហេតុអ្វី ហើយដោយប្រើទិន្នន័យអ្វី?",
}
LOOK_FOR_MISSING = {
    "id": "look_for_missing",
    "cues": [
        ["ពិនិត្យ", "តម្លៃលក់", "បាត់"], ["ពិនិត្យ", "តម្លៃលក់", "ខ្វះ"],
        ["ឆែក", "តម្លៃលក់", "បាត់"], ["ឆែក", "តម្លៃលក់", "ខ្វះ"],
        ["ផ្ទៀងផ្ទាត់", "តម្លៃលក់", "បាត់"], ["ផ្ទៀងផ្ទាត់", "តម្លៃលក់", "ខ្វះ"],
    ],
    "note": "ការពិនិត្យរកតម្លៃលក់ដែលខ្វះ",
}
COMPARE_BRANCHES = {
    "id": "compare_branches",
    "cues": [
        ["សាខា", "មើលទៅ", "លក់តិច"], ["សាខា", "ទាបជាង", "ការពិត"],
        ["ប្រៀបធៀប", "ខុស"], ["ប្រៀបធៀប", "មិនស្មើ"],
        ["តួលេខសរុប", "ទាបជាង"], ["ប្រៀបធៀប", "ទិន្នន័យមិនគ្រប់"],
    ],
    "note": "ផលប៉ះពាល់នៃទិន្នន័យខ្វះលើការប្រៀបធៀបសាខា",
    "advice": "ពន្យល់ថាសាខាដែលខ្វះទិន្នន័យអាចមើលទៅដូចជាលក់តិចជាងការពិត ហើយបញ្ជាក់ដែនកំណត់នេះមុនប្រៀបធៀប។",
}
EXTENSION_CHECKS = {
    QUESTION_ID: COMPARE_BRANCHES,
    "DA-008": {
        "id": "audit_duplicates",
        "cues": [["ប្រៀបធៀប", "សរុប", "មុន", "ក្រោយ"], ["ផ្ទៀងផ្ទាត់", "សរុប", "ប្រភព"],
                 ["គណនាឡើងវិញ", "ផ្ទៀងផ្ទាត់", "វិក្កយបត្រ"]],
        "note": "ការត្រួតពិនិត្យតួលេខសរុបក្រោយដកជួរស្ទួន",
        "advice": "ប្រៀបធៀបតួលេខលក់សរុបមុននិងក្រោយដកជួរស្ទួន ហើយផ្ទៀងផ្ទាត់ភាពខុសគ្នាជាមួយឯកសារដើម។",
    },
    "DA-009": {
        "id": "test_sales_cause",
        "cues": [["អស់ស្តុក", "កំណត់ត្រាស្តុក"], ["អស់ស្តុក", "ទិន្នន័យស្តុក"],
                 ["អស់ស្តុក", "ថ្ងៃ"], ["តម្លៃ", "ប្រវត្តិតម្លៃ"], ["ប្រូម៉ូសិន", "កាលវិភាគ"],
                 ["ប្រូម៉ូសិន", "ប្រៀបធៀប", "ថ្ងៃ"]],
        "note": "ការផ្ទៀងផ្ទាត់មូលហេតុដែលអាចធ្វើឱ្យការលក់ធ្លាក់",
        "advice": "លើកមូលហេតុមួយដែលអាចផ្ទៀងផ្ទាត់បាន។ ឧទាហរណ៍ ប្រៀបធៀបថ្ងៃដែលការលក់ធ្លាក់ជាមួយថ្ងៃអស់ស្តុកក្នុងកំណត់ត្រាស្តុក។",
    },
}
SPOKEN_SIGN_OFF = "អរគុណ។ អ្នកអាចមើលមតិកែលម្អនៅលើអេក្រង់។"
ZERO_WARNING = "សូមចំណាំថាតម្លៃលក់ដែលខ្វះអាចមានន័យខុសពីការលក់ស្មើសូន្យ។"
AUDIO_FORMATS = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/mp4": "mov",
    "video/mp4": "mov",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
}
asr_lock = Lock()
tts_lock = Lock()
logger = logging.getLogger(__name__)


class SpeechUnavailable(RuntimeError):
    pass


def speech_available():
    return (
        all(path.is_file() for path in (TTS_MODEL, TTS_METADATA))
        and all(find_spec(name) is not None for name in ("numpy", "onnxruntime"))
        and (krama.assets_available(KRAMA_DIR)
             or (WHISPER_MODEL.is_file() and find_spec("pywhispercpp") is not None))
        and shutil.which("ffmpeg") is not None
    )


def prompt(prompt_id=QUESTION_ID):
    text = " ".join(SCENARIOS[prompt_id][1]) if prompt_id in SCENARIOS else FOLLOW_UPS[prompt_id]
    return {"id": prompt_id, "text": text}


def next_prompt(assessment):
    missing = assessment["unconfirmed_checks"]
    if assessment.get("looking_for_values") and "measure_missing" in missing:
        return prompt("measure_missing")
    if missing:
        return prompt(missing[0])
    if not assessment.get("extension_covered"):
        return prompt(EXTENSION_CHECKS[assessment["question_id"]]["id"])


def assess_first_answer(engine, answer, question_id=QUESTION_ID):
    assessment = engine.assess(question_id, answer)
    segments = clauses(answer)
    if not assessment["unconfirmed_checks"]:
        extension = EXTENSION_CHECKS[question_id]
        assessment["extension_covered"] = bool(find_match(extension, segments))
        if assessment["extension_covered"] and assessment["status"] == "coaching":
            assessment["feedback"] = f"អ្នកបានពន្យល់ពី{extension['note']} ហើយគ្របដណ្តប់ចំណុចសំខាន់ៗនៃសំណួរនេះ។"
    if question_id != QUESTION_ID or assessment["status"] != "needs_detail":
        return assessment
    action = find_match(LOOK_FOR_MISSING, segments)
    if not action:
        return assessment

    # The answer describes a check. The source itself is still unconfirmed.
    return {
        **assessment,
        "looking_for_values": True,
        "evidence": [{"kind": "recognized_detail", "key": action.key, "quote": action.quote, "note": action.note}],
        "feedback": "អ្នកបាននិយាយថានឹងពិនិត្យរកតម្លៃលក់ដែលខ្វះ។ "
                    "បន្ថែមថាអ្នកនឹងរាប់ចំនួនជួរដែលខ្វះតម្លៃលក់ដោយរបៀបណា។",
    }


def assess_follow_up(engine, prompt_id, answer, question_id=QUESTION_ID):
    assessment = engine.assess(question_id, answer)
    if assessment["status"] in ("answer_needed", "needs_correction"):
        return assessment
    extension = EXTENSION_CHECKS[question_id]
    rule = extension if prompt_id == extension["id"] else next(
        rule for rule in engine.rules[question_id]["checks"] if rule["id"] == prompt_id
    )
    match = find_match(rule, clauses(answer))
    if match:
        feedback = f"ឃ្លា «{match.quote}» បង្ហាញថាអ្នកបានពន្យល់ពី{match.note}។"
        return {
            "status": "coaching", "feedback": feedback,
            "spoken_detail": f"អ្នកបានពន្យល់ពី{match.note}។",
        }
    quote = excerpt(answer.strip())
    return {
        "status": "needs_detail", "feedback": f"អ្នកឆ្លើយថា «{quote}»។ {rule['advice']}",
        "spoken_detail": rule["advice"],
    }


def spoken_reply(assessment, follow_up):
    """Speak a short response and keep literal answer excerpts on screen."""
    if assessment["status"] == "answer_needed":
        return ""
    detail = ""
    if assessment["status"] == "needs_correction":
        detail = (ZERO_WARNING if assessment["question_id"] == QUESTION_ID else
                  next(item["note"] for item in assessment["evidence"] if item["kind"] == "concern"))
    if follow_up:
        if not detail:
            recognized = next((item["note"] for item in assessment["evidence"]
                               if item["kind"] == "recognized_detail"), "")
            if recognized:
                detail = f"ខ្ញុំបានឮអ្នកលើកពី{recognized}។"
        return " ".join(part for part in ("អរគុណ។", detail, follow_up["text"]) if part)
    return " ".join(part for part in (detail or assessment.get("spoken_detail"), SPOKEN_SIGN_OFF) if part)


@lru_cache(maxsize=1)
def load_whisper():
    from pywhispercpp.model import Model

    return Model(
        str(WHISPER_MODEL), context_params={"use_gpu": False}, n_threads=4, language="km", no_context=True,
        print_progress=False, print_realtime=False, print_timestamps=False,
    )


def transcribe(audio, media_type, *, context=None, originals=None):
    if not speech_available():
        raise SpeechUnavailable("Local speech is unavailable. Check the voice setup in the README.")
    import numpy as np

    try:
        decoded = subprocess.run(
            [
                "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
                "-protocol_whitelist", "pipe", "-f", AUDIO_FORMATS[media_type], "-i", "pipe:0",
                "-map", "0:a:0", "-t", str(MAX_SECONDS + 1), "-ac", "1",
                "-ar", str(SAMPLE_RATE), "-f", "f32le", "pipe:1",
            ],
            input=audio, capture_output=True, check=True, timeout=12,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise ValueError("This recording could not be read. Try recording again.") from error

    samples = np.frombuffer(decoded.stdout, dtype="<f4")
    if samples.size < SAMPLE_RATE // 5 or np.max(np.abs(samples)) < 0.0002:
        raise ValueError("No speech was detected. Try recording again.")
    if samples.size > (MAX_SECONDS + 0.75) * SAMPLE_RATE:
        raise ValueError(f"Record up to {MAX_SECONDS} seconds per answer.")
    try:
        with asr_lock:
            if krama.assets_available(KRAMA_DIR):
                text = krama.transcribe(samples, KRAMA_DIR, accounting_terms=True,
                                        context=context, originals=originals)
            else:
                segments = load_whisper().transcribe(samples.copy())
                text = " ".join(segment.text.strip() for segment in segments)
    except Exception as error:
        logger.exception("Local Khmer transcription failed")
        raise SpeechUnavailable("Transcription could not start. Try recording again.") from error
    text = unicodedata.normalize("NFC", text.replace("\ufffd", "").strip())
    if not any("\u1780" <= char <= "\u17b3" for char in text):
        raise ValueError("No Khmer words were detected. Try speaking again or type your answer.")
    return text


@lru_cache(maxsize=1)
def load_tts():
    import onnxruntime as ort

    ort.disable_telemetry_events()
    meta = json.loads(TTS_METADATA.read_text(encoding="utf-8"))
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(str(TTS_MODEL), sess_options=options, providers=["CPUExecutionProvider"])
    return session, meta


@lru_cache(maxsize=24)
def synthesize(text, *following_sentences):
    if not speech_available():
        raise SpeechUnavailable("Local speech is unavailable. Check the voice setup in the README.")
    import numpy as np

    try:
        with tts_lock:
            session, meta = load_tts()
            vocab = {char: index for index, char in enumerate(meta["vocab"])}
            pcm = []
            for sentence in (text, *following_sentences):
                ids = [vocab[char] for char in unicodedata.normalize("NFC", sentence) if char in vocab]
                if meta["add_blank"]:
                    blank = vocab[meta["blank"]]
                    spaced_ids = [blank] * (2 * len(ids) + 1)
                    spaced_ids[1::2] = ids
                    ids = spaced_ids
                waveform = session.run(None, {
                    "x": np.array([ids], dtype=np.int64),
                    "x_lengths": np.array([len(ids)], dtype=np.int64),
                })[0]
                pcm.append((waveform.clip(-1, 1) * 32767).astype("<i2").tobytes())
        pause = b"\0\0" * (meta["sample_rate"] * 3 // 10)
        output = io.BytesIO()
        with wave.open(output, "wb") as wav_file:
            wav_file.setparams((1, 2, meta["sample_rate"], 0, "NONE", "not compressed"))
            wav_file.writeframes(pause.join(pcm))
        return output.getvalue()
    except Exception as error:
        logger.exception("Local Khmer speech synthesis failed")
        raise SpeechUnavailable("The spoken question could not be played. You can read it and continue.") from error


def spoken_coaching(question_id, answer, result):
    """Keep confirmed HR actions separate from actions still needing evidence."""
    import re
    from sampheas_ai.feedback_review import evidence

    default = result['feedback']
    if result['status'] != 'coaching' or question_id not in ('V3-HR-002', 'V3-HRR-002'):
        return default
    if re.search('មិន|គ្មាន|អត់|ពុំ|កុំ|ឥត', answer):
        return default
    def has(pattern):
        return bool(evidence(answer, pattern))
    if question_id == 'V3-HRR-002':
        if not (has(r'(?:ផ្ទៀង|ឆែក|ពិនិត្យ).{0,14}(?:ថ្ងៃ|កាលបរិច្ឆេទ)ផ្ទេរ')
                and has(r'សុំ.{0,12}កែ.{0,22}(?:ប្រភពដើម|បញ្ជីដើម)')
                and has(r'របាយការណ៍ថ្មី.{0,12}(?:ឆែក|ផ្ទៀង|ពិនិត្យ).{0,26}ផ្នែក')):
            return default
        notes = ['អ្នកបានផ្ទៀងផ្ទាត់ថ្ងៃផ្ទេរ ស្នើឱ្យកែប្រភពដើម និងពិនិត្យផ្នែកក្នុងរបាយការណ៍ថ្មី។']
        if not has(r'(?:ផ្ញើ|ជូន).{0,30}(?:អ្នកទទួល|អ្នកប្រើ|ក្រុម)'):
            notes.append('តើអ្នកបានផ្ញើរបាយការណ៍ដែលកែរួចទៅអ្នកទទួលដើមយ៉ាងដូចម្តេច?')
        if not has(r'(?:កត់|សរសេរ|រក្សាទុក).{0,18}(?:មូលហេតុ|ហេតុផល)'):
            notes.append('បញ្ជាក់ផងថាអ្នកកត់មូលហេតុនៃការកែប្រែនៅឯណា។')
        return ' '.join(notes)
    if (has(r'ពេលថ្មី|ជម្រើស') and has(r'(?:សុំ|ស្នើ).{0,12}បញ្ជាក់.{0,8}បេក្ខជន')
            and has(r'កែប្រតិទិន')):
        notes = ['អ្នកបានលើកឡើងពីជម្រើសពេលថ្មី សុំការបញ្ជាក់ពីបេក្ខជន និងកែប្រតិទិន។']
        if not has(r'(?:ផ្ញើ|ជូនដំណឹង|ប្រាប់).{0,36}(?:អ្នកចូលរួម|ភាគី|ទាំងពីរ)'):
            notes.append('តើអ្នកជូនដំណឹងអំពីពេលថ្មីទៅភាគីទាំងពីរតាមរបៀបណា?')
        return ' '.join(notes)
    return default
