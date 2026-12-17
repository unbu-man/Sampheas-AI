"""Preserve greedy decoding for the Colab CPU benchmark."""

import hashlib
import json


class TokenProgress:
    def __init__(self, entries, emit):
        self.entries = entries
        self.emit = emit

    def for_prompt(self, token_ids, limit):
        key = hashlib.sha256(json.dumps([token_ids, limit]).encode()).hexdigest()
        return TokenStream(self, key)


class TokenStream:
    def __init__(self, progress, key):
        self.progress = progress
        self.key = key
        saved = progress.entries.get(key, {"tokens": [], "finished": False})
        self.tokens = list(saved["tokens"])
        self.finished = saved["finished"]
        self.skip_prompt = True

    def put(self, value):
        if self.skip_prompt:
            self.skip_prompt = False
            return
        self.tokens.extend(value.reshape(-1).tolist())
        if len(self.tokens) == 1 or len(self.tokens) % 8 == 0:
            self.save(finished=False)

    def end(self):
        self.save(finished=True)

    def save(self, *, finished):
        self.finished = finished
        record = {"tokens": self.tokens.copy(), "finished": finished}
        self.progress.entries[self.key] = record
        self.progress.emit(self.key, record)
