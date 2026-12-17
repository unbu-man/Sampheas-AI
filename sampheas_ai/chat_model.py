"""Connect the interview assistant to a local llama.cpp chat server."""

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import os
from threading import Lock
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from sampheas_ai.assistant import canonical, matched_topics
from sampheas_ai.scenario_routing import COMPLETION_REMINDERS, FILE_AND_DATE_REMINDERS, route_scenario


GENERATOR_LOAD_LOCK = Lock()
SCENARIO_CHECKS = {
    "receiving_stock": (
        "For damaged or suspect stock, separate it from usable stock, inspect the package and contents if safe, "
        "record the condition and the quantity of affected units or cartons, and notify the responsible person "
        "before accepting or releasing the stock."
    ),
    "candidate_records": (
        "For confidential personnel records, withhold them while checking the requester's purpose and access "
        "with the responsible data owner. If sharing is permitted, offer only the minimum approved details, "
        "such as an authorized summary. Explain what you can share and through which approved channel."
    ),
    "campaign_measurement": (
        "For a sudden change after a tracking update, test the new setup and cross-check the result against "
        "an independent source, such as source-system logs or completed transactions. Explicitly label the "
        "affected figures provisional while checking. Share the next update and confirm the figures after the fix."
    ),
    "source_codes": (
        "When reconciling source codes or identifiers, keep the original values and their source intact. "
        "Check each source definition or codebook, document the verified mapping, and put standardized values "
        "in a separate field or working copy. Flag unresolved differences instead of assuming equivalence."
    ),
    "shared_files": (
        "For a shared-file permission or save issue, verify the appropriate access with the file owner. "
        "Use an authorized test edit or approved copy, save it, reopen it, and check that the change persisted. "
        "If the test still fails, hand off the error and the checks already performed."
    ),
}
DETAILED_SCENARIO_CHECKS = {
    "candidate_records": (
        "Withhold confidential candidate or staff records until both checks are complete. First, directly ask "
        "the requester why they need the records and what decision the information will support. Second, "
        "verify that the data owner authorizes the requester for that purpose. State both checks separately. "
        "A general question about permission does not answer the purpose question. If approved, offer a "
        "summary with only the necessary information through an authorized channel."
    ),
    "shared_files": (
        "For a shared-file permission or save issue, ask the file owner to confirm who may edit the file. "
        "Check the write or lock status. With approval, make a small test edit in the intended location or an "
        "approved copy. Explicitly say you will save and reopen that same file and verify the change is still "
        "there. A successful save notification alone does not verify persistence. If the test fails, send the "
        "owner or support team the exact error and results of the checks."
    ),
}
SCHEDULE_GAP_CHECK = (
    "When a break or setup interval belongs between appointments, count one gap for each adjacent pair. "
    "There are n - 1 gaps for n appointments. Do not charge another gap before the first or after the last "
    "unless the question requires it. Express the total as n times the appointment length plus (n - 1) times "
    "the gap length. Demonstrate the proposed count fits the available time and the next count exceeds it. "
    "Check that the formula, spoken explanation, and any schedule use the same number of gaps."
)
PENDING_FILE_ANSWER = (
    "ខ្ញុំនឹងរក្សាសិទ្ធិចូលប្រើដូចដើម រហូតដល់ម្ចាស់ឯកសារអនុម័ត។ ខ្ញុំនឹងប្រាប់ក្រុមថា "
    "ខ្ញុំនឹងផ្ញើព័ត៌មានដែលត្រូវកែតាមបណ្តាញដែលបានអនុម័ត ទៅអ្នកដែលមានសិទ្ធិកែឯកសារនេះរួចហើយ "
    "ដើម្បីឱ្យគាត់បញ្ចូលការកែឥឡូវនេះ។ បើរកអ្នកកែដែលមានសិទ្ធិមិនបាន ខ្ញុំនឹងប្រើតែច្បាប់ចម្លងដែលបានអនុម័តជាមុន "
    "ហើយប្រាប់ក្រុមថាឯកសារដើមនៅរង់ចាំការអនុញ្ញាត។\n\n"
    "បើម្ចាស់អនុម័តពេលក្រោយ ខ្ញុំនឹងកំណត់សិទ្ធិកែត្រឹមឯកសារ ឬផ្នែកដែលចាំបាច់សម្រាប់ការងារ។ "
    "ខ្ញុំនឹងឱ្យបុគ្គលិកនោះប្រើគណនីរបស់ខ្លួន ធ្វើការកែតូចមួយដែលបានអនុញ្ញាត រួចរក្សាទុក បិទ "
    "និងបើកឯកសារដដែលឡើងវិញ។ គាត់ត្រូវផ្ទៀងផ្ទាត់ថាការកែនៅតែមាន។ "
    "បើមិនឃើញការកែ ខ្ញុំនឹងកត់ត្រាកំហុសពិតប្រាកដ ហើយជូនដំណឹងដល់ម្ចាស់ឯកសារ ឬក្រុមជំនួយ។"
)


def apply_file_approval_workflow(answer, route):
    return PENDING_FILE_ANSWER if route == "pending_file_approval" else answer


def scenario_checklist(question, *, detailed=False, routing=False, completion=False, approval_dates=False):
    route, instruction = route_scenario(question, complete=completion, approval_dates=approval_dates) if routing else (None, "")
    if route:
        checks = [instruction or DETAILED_SCENARIO_CHECKS[route]]
    else:
        topics = matched_topics(question)
        if routing:
            topics.discard("shared_files")
        checks = [DETAILED_SCENARIO_CHECKS.get(topic, text) if detailed else text
                  for topic, text in SCENARIO_CHECKS.items() if topic in topics]
    if detailed:
        compact = canonical(question)
        if any(phrase in compact for phrase in ("ចន្លោះ", "គម្លាត", "សម្រាក", "buffer", "gap")) and any(
            phrase in compact for phrase in ("នាទី", "ម៉ោង", "minute", "hour")
        ):
            checks.append(SCHEDULE_GAP_CHECK)
    if not checks:
        return ""
    return "\n\nScenario checklist. Apply only the checks that address the actual question.\n" + "\n".join(checks)


class GemmaServer:
    max_new_tokens = 1152

    def __init__(self, url, model="sampheas-gemma", parallelism=3, timeout=240, *, stream=False):
        endpoint = urlsplit(url)
        if endpoint.scheme != "http" or endpoint.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("The interview model server must use a local HTTP URL.")
        self.endpoint = url.rstrip("/") + "/v1/chat/completions"
        self.model = model
        self.parallelism = parallelism
        self.timeout = timeout
        self.stream = stream

    def __call__(self, messages):
        answer = self.request(messages, thinking=True, max_new_tokens=self.max_new_tokens)
        return answer or self.request(messages, thinking=False, max_new_tokens=self.max_new_tokens)

    def generate_batch(self, conversations, thinking=True, max_new_tokens=None):
        limit = max_new_tokens or self.max_new_tokens
        with ThreadPoolExecutor(max_workers=self.parallelism) as workers:
            return list(workers.map(lambda messages: self.request(messages, thinking, limit), conversations))

    def choose_batch(self, requests):
        outputs = self.generate_batch([messages for messages, _ in requests], thinking=False, max_new_tokens=6)
        results = []
        for raw, (_, options) in zip(outputs, requests, strict=True):
            choice = raw.strip().strip("().:[]`").strip().upper()
            results.append(choice if choice in options else None)
        return results

    def request(self, messages, thinking, max_new_tokens):
        payload = {
            "model": self.model, "messages": messages, "stream": self.stream,
            "temperature": 0, "seed": 42, "max_tokens": max_new_tokens,
            "chat_template_kwargs": {"enable_thinking": thinking},
        }
        request = Request(self.endpoint, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=self.timeout) as response:
            if self.stream:
                chunks = []
                for line in response:
                    if not line.startswith(b"data:"):
                        continue
                    packet = line.removeprefix(b"data:").strip()
                    if packet == b"[DONE]":
                        return "".join(chunks).strip()
                    choices = json.loads(packet).get("choices") or []
                    for choice in choices:
                        chunks.append(choice.get("delta", {}).get("content") or "")
                        if choice.get("finish_reason"):
                            return "".join(chunks).strip()
                raise ConnectionError("Gemma's response stream ended before the reply was complete.")
            message = json.load(response)["choices"][0]["message"]
        return (message.get("content") or "").strip()


class TransformersGemma:
    max_new_tokens = 896

    def __init__(self, snapshot, *, device="cuda:0"):
        import torch
        from transformers import AutoConfig, AutoModelForImageTextToText, AutoProcessor

        self.torch = torch
        self.processor = AutoProcessor.from_pretrained(snapshot, local_files_only=True)
        self.tokenizer = self.processor.tokenizer
        self.tokenizer.padding_side = "left"
        config = AutoConfig.from_pretrained(snapshot, local_files_only=True)
        dtype = torch.float32 if device == "cpu" else torch.float16
        config.quantization_config["bnb_4bit_compute_dtype"] = "float32" if device == "cpu" else "float16"
        self.model = AutoModelForImageTextToText.from_pretrained(
            snapshot, config=config, local_files_only=True, device_map={"": device}, dtype=dtype,
            attn_implementation="eager",
        ).eval()
        if not self.model.is_loaded_in_4bit:
            raise RuntimeError("Expected the pre-quantized Gemma checkpoint.")
        self.thought = self.tokenizer.convert_tokens_to_ids("<|channel>")
        self.thought_end = self.tokenizer.convert_tokens_to_ids("<channel|>")
        self.lock = Lock()
        self.token_progress = None

    def __call__(self, messages):
        return self.generate_batch([messages])[0]

    def generate_batch(self, conversations, thinking=True, max_new_tokens=None):
        with self.lock:
            return self._generate_batch(conversations, thinking, max_new_tokens)

    def choose_batch(self, requests):
        """Select one permitted answer token without generating a prose verdict."""
        if not requests:
            return []
        with self.lock, self.torch.inference_mode():
            rendered = [self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True, enable_thinking=False,
            ) for messages, _ in requests]
            inputs = self.tokenizer(rendered, padding=True, add_special_tokens=False,
                                    return_tensors="pt").to(self.model.device)
            logits = self.model(**inputs, use_cache=False, logits_to_keep=1).logits[:, -1, :]
            results = []
            for row, (_, options) in zip(logits, requests, strict=True):
                tokens = {}
                for option in options:
                    for spelling in (option, " " + option):
                        ids = self.tokenizer.encode(spelling, add_special_tokens=False)
                        if len(ids) == 1:
                            tokens[ids[0]] = option
                if not tokens:
                    raise ValueError("Gemma tokenizer cannot represent the verdict options.")
                best = row[list(tokens)].argmax().item()
                results.append(list(tokens.values())[best])
            return results

    def _generate_batch(self, conversations, thinking, max_new_tokens):
        limit = max_new_tokens or self.max_new_tokens
        rendered = [self.processor.apply_chat_template(
            conversation, tokenize=False, add_generation_prompt=True, enable_thinking=thinking,
        ) for conversation in conversations]
        inputs = self.tokenizer(rendered, padding=True, add_special_tokens=False, return_tensors="pt").to(self.model.device)
        if self.token_progress is not None:
            token_rows = [self.resume_tokens(inputs, limit)]
        else:
            with self.torch.inference_mode():
                output = self.model.generate(**inputs, do_sample=False, max_new_tokens=limit,
                                             pad_token_id=self.tokenizer.pad_token_id, use_cache=True)
            token_rows = output[:, inputs["input_ids"].shape[1]:].tolist()
        responses = []
        for index, tokens in enumerate(token_rows):
            if self.thought_end in tokens:
                tokens = tokens[tokens.index(self.thought_end) + 1:]
            elif self.thought in tokens:
                tokens = []
            answer = self.tokenizer.decode(tokens, skip_special_tokens=True).strip()
            if not answer and thinking:
                answer = self._generate_batch(conversations[index:index + 1], False, limit)[0]
            responses.append(answer)
        return responses

    def resume_tokens(self, inputs, limit):
        ids = inputs["input_ids"]
        mask = inputs["attention_mask"]
        if ids.shape[0] != 1 or set(inputs) != {"input_ids", "attention_mask"}:
            raise ValueError("CPU decoding checkpoints require one text prompt at a time.")
        stream = self.token_progress.for_prompt(ids[0].tolist(), limit)
        remaining = limit - len(stream.tokens)
        eos = self.model.generation_config.eos_token_id
        stop_tokens = {eos} if isinstance(eos, int) else set(eos or ())
        already_stopped = bool(stream.tokens and stream.tokens[-1] in stop_tokens)
        if stream.finished or not remaining or already_stopped:
            return stream.tokens
        if stream.tokens:
            prefix = ids.new_tensor([stream.tokens])
            ids = self.torch.cat((ids, prefix), dim=1)
            mask = self.torch.cat((mask, mask.new_ones(prefix.shape)), dim=1)
        with self.torch.inference_mode():
            self.model.generate(input_ids=ids, attention_mask=mask, do_sample=False, max_new_tokens=remaining,
                                pad_token_id=self.tokenizer.pad_token_id, use_cache=True, streamer=stream)
        return stream.tokens


class InterviewGenerator:
    """Draft the complete response, then render it in Khmer."""

    max_new_tokens = 448

    def __init__(self, backend, review=False, scenario_guidance=False, scenario_details=False, scenario_routing=False,
                 scenario_completion=False, scenario_approval_dates=False, final_review=False, file_workflow=False):
        self.backend = backend
        self.review = review
        self.final_review = final_review and review
        self.scenario_guidance = review and scenario_guidance
        self.scenario_routing = self.scenario_guidance and scenario_routing
        self.scenario_details = self.scenario_guidance and (scenario_details or scenario_routing)
        self.scenario_completion = self.scenario_routing and scenario_completion
        self.scenario_approval_dates = self.scenario_completion and scenario_approval_dates
        self.file_workflow = file_workflow and self.scenario_approval_dates
        self.draft_limit = 320 if review else 224
        self.lock = Lock()

    def __call__(self, conversation):
        return self.generate_batch([conversation])[0]

    def generate_batch(self, conversations):
        requests = [conversation[1]["content"].split("Reference examples for background", 1)[0]
                    for conversation in conversations]
        scenario_questions = [request.partition("User's question\n")[-1] for request in requests] if self.scenario_completion else requests
        checklists = [
            scenario_checklist(question, detailed=self.scenario_details, routing=self.scenario_routing,
                               completion=self.scenario_completion, approval_dates=self.scenario_approval_dates)
            if self.scenario_guidance else ""
            for question in scenario_questions
        ]
        routes = [route_scenario(question, complete=True, approval_dates=self.scenario_approval_dates)[0]
                  if self.scenario_completion else None for question in scenario_questions]
        draft_instruction = (
            "Before drafting, list the separate requests in the question and the facts or constraints that matter. "
            "Then write a direct interview answer in English. Give one concrete response to every request. "
            "For a workplace situation, explain your immediate action, who or what you would verify, and the "
            "specific next step or result. Distinguish confirmed facts from what you still need to check. "
            "If the question asks for an explanation, include the reason or a short example. If it asks for a "
            "calculation or code, show the work and check it against the original question. Keep the draft concise."
            if self.review else (
                "Give the complete answer in English in at most 85 words. "
                "Read every part of the question. Begin directly with the answer, without a title or introduction. "
                "Include each requested action, the exact item to verify, and the concrete outcome or follow-up. "
                "For arithmetic, work out the exact result and check it before writing the answer."
            )
        )
        draft_tasks = [
            [{"role": "system", "content": conversation[0]["content"].replace(
                "Answer the actual question in natural Khmer.", "For this drafting step, answer in English."
             )}, {"role": "user", "content": conversation[1]["content"] + "\n\n" + draft_instruction + checklist}]
            for conversation, checklist in zip(conversations, checklists, strict=True)
        ]
        with self.lock:
            drafts = self.backend.generate_batch(draft_tasks, thinking=False, max_new_tokens=self.draft_limit)
            if self.review:
                drafts = self.review_drafts(conversations, drafts, checklists)
            answer_label = "English answer" if self.review else "Draft answer"
            render_instruction = (
                "Translate the English answer into natural Khmer for a job interview. Keep the order of the steps, "
                "every check, every condition, and any promised update or success test. Use short sentences or steps "
                "and keep the whole answer. Keep exact numbers, equations, and code as written. Use Khmer words for "
                "ordinary prose. Return only the final answer."
                if self.review else "Render the complete answer in three or four short Khmer sentences."
            )
            final_tasks = [
                [
                    {"role": "system", "content": (
                        "Write natural Khmer for a job interview. Output only the answer, without a title or opening phrase. "
                        "Preserve every concrete action and number. Keep technical identifiers and equations intact."
                        + (" " + FILE_AND_DATE_REMINDERS[route]
                           if self.scenario_approval_dates and route in FILE_AND_DATE_REMINDERS else "")
                    )},
                    {"role": "user", "content": f"Original question in Khmer\n{request}\n"
                     f"{answer_label}\n{draft}\n\n{render_instruction}"
                     + (f"\n\nFinal checks for the answer. {COMPLETION_REMINDERS[route]}" if route in COMPLETION_REMINDERS else "")},
                ]
                for request, draft, route in zip(requests, drafts, routes, strict=True)
            ]
            answers = self.backend.generate_batch(final_tasks, thinking=False, max_new_tokens=self.max_new_tokens)
            if self.final_review:
                answers = self.review_khmer_answers(requests, drafts, answers, checklists)
            if self.file_workflow:
                answers = [apply_file_approval_workflow(answer, route)
                           for answer, route in zip(answers, routes, strict=True)]
            return answers

    def review_khmer_answers(self, requests, drafts, answers, checklists):
        instruction = (
            "Check the Khmer interview answer against the user's actual question. Read every independent request, "
            "including what to do, why, what to report, and any required example or numerical result. Treat an "
            "unstated reason, requested outcome, concrete example, or result as missing. For a general question, "
            "give the requested definition or distinction and explain how or why it matters in practice. For a "
            "rate or service measure, state what is counted, what it is divided by, and the observation window "
            "when those details are relevant. For workplace scenarios, keep the named responsibilities, "
            "permissions, verification, and follow-up concrete. Use only facts supplied by the question and "
            "label suggested details as examples. Use the English draft as a cross-check; the question controls. "
            "Keep an answer that covers the question and contains no material error. In that case output only "
            "KEEP. Otherwise output REVISE on its own line, followed by the complete corrected answer in natural "
            "Khmer. Preserve correct reasoning, exact numbers, and code from the current answer. Do not output "
            "an explanation of your edits."
        )
        tasks = [
            [
                {"role": "system", "content": instruction + checklist},
                {"role": "user", "content": f"{request}\n\nEnglish draft for cross-check\n{draft}"
                 f"\n\nCurrent answer in Khmer\n{answer}"},
            ]
            for request, draft, answer, checklist in zip(requests, drafts, answers, checklists, strict=True)
        ]
        reviews = self.backend.generate_batch(tasks, thinking=False, max_new_tokens=560)
        revised = []
        for answer, review in zip(answers, reviews, strict=True):
            decision, _, replacement = review.strip().partition("\n")
            replacement = replacement.strip()
            if decision.strip() == "REVISE" and any("\u1780" <= char <= "\u17d3" for char in replacement):
                revised.append(replacement)
            else:
                revised.append(answer)
        return revised

    def review_drafts(self, conversations, drafts, checklists):
        instruction = (
            "Edit a job-interview answer. Reread the original question clause by clause and verify each request "
            "against the draft. Fix any omission or contradiction. Keep the specific correct details. For a scenario, "
            "say what you would do first, what evidence or authority you would check, and what you would tell the "
            "affected person or retest afterward. Give a specific follow-up if asked. Before a payment, data change, "
            "or disclosure, check the evidence or permission; keep original records available for review. For "
            "troubleshooting, test the original symptom after a change and say what to do if it persists. For reports, "
            "compare like with like and label figures as provisional if still unverified. When asked for a reason, "
            "explain why, rather than repeating the steps. Check the calculation, including which units, denominator, "
            "and intervals apply. Make sure code and prose agree. Use details from the actual question, and label "
            "hypothetical examples as examples. Return only the revised English answer, ready to translate, in up to 135 words."
        )
        checks = [
            [{"role": "system", "content": instruction + checklist},
             {"role": "user", "content": f"{original[1]['content'].split('Reference examples for background', 1)[0]}\n\nDraft\n{draft}"}]
            for original, draft, checklist in zip(conversations, drafts, checklists, strict=True)
        ]
        return self.backend.generate_batch(checks, thinking=False, max_new_tokens=320)


@lru_cache(maxsize=1)
def configured_generator():
    url = os.getenv("SAMPHEAS_CHAT_SERVER_URL")
    snapshot = os.getenv("SAMPHEAS_CHAT_MODEL_PATH")
    review = os.getenv("SAMPHEAS_CHAT_REVIEW", "1") == "1"
    guidance = os.getenv("SAMPHEAS_CHAT_SCENARIOS", "1") == "1"
    details = os.getenv("SAMPHEAS_CHAT_SCENARIO_DETAILS") == "1"
    routing = os.getenv("SAMPHEAS_CHAT_SCENARIO_ROUTING", "1") == "1"
    completion = os.getenv("SAMPHEAS_CHAT_SCENARIO_COMPLETION", "1") == "1"
    approval_dates = os.getenv("SAMPHEAS_CHAT_SCENARIO_APPROVAL_DATES") == "1"
    final_review = os.getenv("SAMPHEAS_CHAT_FINAL_REVIEW") == "1"
    file_workflow = os.getenv("SAMPHEAS_CHAT_FILE_WORKFLOW") == "1"
    if url:
        return InterviewGenerator(GemmaServer(url), review=review, scenario_guidance=guidance,
                                  scenario_details=details, scenario_routing=routing, scenario_completion=completion,
                                  scenario_approval_dates=approval_dates, final_review=final_review,
                                  file_workflow=file_workflow)
    if snapshot:
        return InterviewGenerator(TransformersGemma(snapshot), review=review, scenario_guidance=guidance,
                                  scenario_details=details, scenario_routing=routing, scenario_completion=completion,
                                  scenario_approval_dates=approval_dates, final_review=final_review,
                                  file_workflow=file_workflow)
    return None


def available_generator(messages):
    with GENERATOR_LOAD_LOCK:
        generator = configured_generator()
    if generator is None:
        return ""
    try:
        return generator(messages)
    except (URLError, TimeoutError):
        return ""
