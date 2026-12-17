"""Run the Krama Khmer INT8 recognizer locally on 16 kHz mono PCM."""

import json
from functools import lru_cache

from sampheas_ai.khmer_terms import interview_suggestion, resolve_accounting_terms


ENCODER = "encoder.int8.onnx"
FEATURE_PARAMS = "logmel_params.npz"
VOCAB = "vocab.json"
SAMPLE_RATE = 16_000
WINDOW_LENGTH = 320
FRAME_STEP = 160
FFT_LENGTH = 512
MAX_CHUNK_SAMPLES = 25 * SAMPLE_RATE
FIRST_TEXT_TOKEN = 5


def assets_available(directory):
    return all((directory / name).is_file() for name in (ENCODER, FEATURE_PARAMS, VOCAB))


@lru_cache(maxsize=1)
def load(directory):
    import numpy as np
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    ort.disable_telemetry_events()
    encoder = ort.InferenceSession(
        str(directory / ENCODER), sess_options=options, providers=["CPUExecutionProvider"],
    )
    with np.load(directory / FEATURE_PARAMS, allow_pickle=False) as features:
        window = features["window"]
        mel_filters = features["mel_filters"]
    tokens = tuple(json.loads((directory / VOCAB).read_text(encoding="utf-8"))["tokens"])
    return encoder, window, mel_filters, tokens


def audio_chunks(samples):
    """Split recordings over 25 seconds at a quiet interval near the limit."""
    import numpy as np

    while samples.size > MAX_CHUNK_SAMPLES:
        valley = SAMPLE_RATE // 10
        search_start = 20 * SAMPLE_RATE
        search = samples[search_start:MAX_CHUNK_SAMPLES]
        windows = np.lib.stride_tricks.sliding_window_view(search, valley)[::valley // 2]
        split = search_start + (int(np.argmin(np.mean(windows**2, axis=1))) + 1) * (valley // 2)
        yield samples[:split]
        samples = samples[split:]
    yield samples


def transcribe(samples, directory, *, accounting_terms=False, context=None, originals=None):
    """Decode Krama's CTC output using its published features and vocabulary."""
    import numpy as np

    encoder, window, mel_filters, tokens = load(directory)
    parts = []
    for chunk in audio_chunks(samples):
        # The model takes 20 ms windows at 10 ms intervals with 10 ms of left padding.
        padded = np.pad(chunk, (FRAME_STEP, 0))
        frames = np.lib.stride_tricks.sliding_window_view(padded[:-1], WINDOW_LENGTH)[::FRAME_STEP]
        spectrum = np.abs(np.fft.rfft(frames * window, n=FFT_LENGTH)).astype(np.float32)
        features = np.log(spectrum @ mel_filters + np.float32(0.001))[None].astype(np.float32)
        logits, valid_frames = encoder.run(
            ["logits", "encoder_mask"],
            {"input_features": features, "feature_mask": np.ones(features.shape[:2], dtype=bool)},
        )
        frames = logits[0, valid_frames[0]]
        best = frames.argmax(axis=-1)
        peaks = []
        previous = -1
        for index, token in enumerate(best):
            if token != previous and token >= FIRST_TEXT_TOKEN:
                peaks.append(index)
            previous = token
        if peaks:
            labels = best[peaks]
            original = (resolve_accounting_terms(frames, tokens, labels, peaks) if accounting_terms
                        else "".join(tokens[label] for label in labels))
            if originals is not None:
                originals.append(original)
            suggestion = interview_suggestion(frames, tokens, labels, peaks, context)
            parts.append(suggestion or original)
    return "។ ".join(parts)
