"""Acoustic checks for Khmer interview terminology and job titles."""

import re
from bisect import bisect_left
from functools import lru_cache
from itertools import accumulate, islice


INVOICE = "វិក្កយបត្រ"
SOURCE_TERMS = (
    INVOICE, "បង្កាន់ដៃ", "ឯកសារ", "របាយការណ៍", "បញ្ជី", "តារាងលក់", "កំណត់ត្រា",
    "កិច្ចសន្យា", "លេខកូដ", "ទិន្នន័យ", "របាយការណ៍ធនាគារ", "លេខបញ្ជាទិញ", "ប្រភព",
)
PREPOSITIONS = ("", "ពី", "ជាមួយ", "តាម", "លើ")
ROW = "ជួរ"
ACCOUNTING_SPAN = re.compile(
    r"(?:ពិនិត្យ|ផ្ទៀងផ្ទាត់|ឆែក|មើល)(?P<source>[\u1780-\u17d3]{3,28}?)ដើម(?!្)"
    r"|(?:រាប់(?:\s*ចំនួន)?|ចំនួន|ប៉ុន្មាន)\s*(?P<row>ជួល)(?=\s*(?:ដែល\s*)?(?:ខ្វះ|បាត់))"
)
MAX_TOKEN_LOSS = 7.0
MIN_SOURCE_MARGIN = 4.0
MAX_ROW_LOSS = 6.0


@lru_cache(maxsize=24)
def encoded_terms(tokens, terms, prefixes=("",)):
    by_initial = {}
    for index, token in enumerate(tokens):
        if index >= 5 and token:
            by_initial.setdefault(token[0], []).append((token, index))
    for options in by_initial.values():
        options.sort(key=lambda item: len(item[0]), reverse=True)

    @lru_cache(maxsize=None)
    def splits(text):
        if not text:
            return ((),)
        choices = by_initial.get(text[0], ())
        possibilities = (
            (index,) + tail
            for label, index in choices if text.startswith(label)
            for tail in splits(text[len(label):])
        )
        return tuple(islice(possibilities, 4))

    return {
        term: [(prefix + term, labels) for prefix in prefixes for labels in splits(prefix + term)]
        for term in terms
    }


def alignment_score(frames, labels):
    """Sum CTC path probabilities for one token sequence in the same audio span."""
    import numpy as np

    sequence = np.zeros(2 * len(labels) + 1, dtype=np.int64)
    sequence[1::2] = labels
    state = np.full(len(sequence), -np.inf)
    state[0] = 0.0
    can_skip = np.zeros(len(sequence), dtype=bool)
    can_skip[2:] = (sequence[2:] != 0) & (sequence[2:] != sequence[:-2])
    for frame in frames:
        advance = np.r_[-np.inf, state[:-1]]
        skip_blank = np.r_[-np.inf, -np.inf, state[:-2]]
        state = frame[sequence] + np.logaddexp(
            np.logaddexp(state, advance), np.where(can_skip, skip_blank, -np.inf),
        )
    return float(np.logaddexp(state[-1], state[-2]))


def invoice_candidate(block, tokens, observed):
    alternatives = encoded_terms(tokens, SOURCE_TERMS, PREPOSITIONS)
    best = {
        term: max((alignment_score(block, sequence), written, len(sequence)) for written, sequence in candidates)
        for term, candidates in alternatives.items() if candidates
    }
    if INVOICE in best and len(best) > 1:
        score, written, length = best[INVOICE]
        competing = max(candidate[0] for term, candidate in best.items() if term != INVOICE)
        if score >= competing + MIN_SOURCE_MARGIN and observed - score <= MAX_TOKEN_LOSS * length:
            return written


def row_candidate(block, tokens, observed):
    # In a missing-row count, prefer ជួរ when the model gave its final
    # consonant enough acoustic support over the similar-sounding ជួល.
    candidates = encoded_terms(tokens, (ROW,))[ROW]
    if any(alignment_score(block, sequence) >= observed - MAX_ROW_LOSS for _, sequence in candidates):
        return ROW


def resolve_accounting_terms(logits, tokens, labels, peaks):
    """Rescore a source document or a missing-row count during decoding."""
    content = "".join(tokens[index] for index in labels)
    boundaries = list(accumulate((len(tokens[index]) for index in labels), initial=0))
    changes = []
    for match in ACCOUNTING_SPAN.finditer(content):
        start, end = match.span(match.lastgroup)
        if match["source"] and any(term in match["source"] for term in SOURCE_TERMS):
            continue
        first = bisect_left(boundaries, start)
        last = bisect_left(boundaries, end)
        if not first or last >= len(peaks) or boundaries[first] != start or boundaries[last] != end:
            continue

        block = logits[peaks[first - 1] + 1 : peaks[last]]
        # Every candidate spans these same frames. Removing each frame's peak
        # from its logits preserves their relative CTC scores.
        block = block - block.max(axis=1, keepdims=True)
        observed = alignment_score(block, labels[first:last])
        candidate = row_candidate if match["row"] else invoice_candidate
        written = candidate(block, tokens, observed)
        if written:
            changes.append((start, end, written))

    for start, end, written in reversed(changes):
        content = content[:start] + written + content[end:]
    return content


# These are vocabulary hints, not mappings from a transcript to a career ID.
# Each hint must cover a whole token span in the recording and have a nearby
# domain cue. Never use a sample answer or the expected role to decode speech.
_CAREER_HINTS = (
    (r"(?:^|ជា|តំណែង|មុខរបរ|ផ្នែក)(?P<term>(?:តិ)?[គកខ]?ណា?ត?នេយ[ោឺ្យ]*ករ?)(?=។|$|នៅ|ផង|សិន)",
     "គណនេយ្យករ", 5.0),
    (r"(?P<term>ទិ(?:ន្ន|ន){1,2}ៃ)(?=ស្តុក|ស្ដុក|ប្រតិបត្តិការ|ស្រាវជ្រាវ|ទីផ្សារ|សេវា|កម្រិត)",
     "ទិន្នន័យ", 6.0),
)
# For behavioral answers require the interviewer to have asked a behavioral
# question and the speaker to have supplied the surrounding evidence.
_BEHAVIOR_HINTS = (
    # Similar final consonants can hide an action. Require an interview
    # object next to the sound as well as evidence in the acoustic frames.
    (r"(?P<term>កប់)(?=.{0,22}(?:លើប័ណ្ណទទួល|ក្នុងបញ្ជី|ក្នុងសៀវភៅ))", "កត់", 2.5),
    (r"(?P<term>ធាប)(?=(?:ថ្ងៃ|កាលបរិច្ឆេទ).{0,16}(?:ផែនការ|អនុម័ត))", "ធៀប", 2.5),
    (r"រាប់(?P<term>ស្[ដត]ុប)(?=ម្[ដត]ងទៀត|ឡើងវិញ)", "ស្តុក", 2.5),
    (r"(?P<term>ទប់)(?=ចម្លើយដើម)", "ទុក", 2.5),
    (r"ចម្លើយដើម.{0,14}សរសេរ(?P<term>កូល)(?=ថ្មី|ក្នុង|ទុក)", "កូដ", 2.5),
    (r"(?:ពិនិត្យ|ឆែក|ផ្ទៀង)(?P<term>វ[ិី]កា.{1,5}បា[តទ]់?)(?=(?:ខ្ញុំ)?ឃើញថា(?:ថ្លៃ|ចំណាយ))",
     INVOICE, 3.5),
    (r"(?:ពិភាក្សា|ក្រុមយើង|យើង)(?:ហើយ|រួច)?(?P<term>ឯភាព)(?=លើ|ប្រើ|បន្ថែម|កំណត់|ថា)",
     "ឯកភាព", 2.0),
    (r"រាប់(?:ទំនិញ|កេស|ស្[តដ]ុក|ប្រអប់)?(?P<term>ឡើនវិញ)", "ឡើងវិញ", 2.0),
    (r"(?P<term>ឆាយ)(?=(?:ថ្ងៃ|កាលបរិច្ឆេទ).{0,18}(?:ផែនការ|អនុម័ត))", "ឆែក", 3.0),
    (r"(?:លើ|ប្រើ|ប្រៀបធៀប)(?P<term>ទិ(?:ន្ន|ន){1,2}ៃ)(?=តែមួយ|ដូចគ្នា|សាកល្បង|តេស្ត)",
     "ទិន្នន័យ", 2.0),
    (r"(?P<term>ផ្អាត)(?=ការ(?:បង់|ទូទាត់|ផ្ញើ|ចេញផ្សាយ))", "ផ្អាក", 1.5),
    (r"(?:ផ្អាក|ពន្យារ|មុន)ការ(?P<term>ចេញផ្សែយ)", "ចេញផ្សាយ", 1.5),
    (r"(?:ពិនិត្យ|ផ្ទៀង|ឆែក)(?P<term>វិក.{1,6}បា[តទ]់?ព្រ)(?=ឃើញ.{0,14}(?:ថ្លៃ|ចំណាយ|លើស))",
     INVOICE, 3.5),
    (r"(?P<term>ឆែលេ[ងយ]វិក.{2,9})(?=នឹងឈ្មោះអ្នកផ្គត់ផ្គង់)", "ឆែកលេខវិក្កយបត្រ", 3.5),
    (r"រាប់(?P<term>ស្រុក)(?=ឡើងវិញ.{0,25}(?:ប្រអប់|កេស|ទំនិញ))", "ស្តុក", 3.0),
    (r"ផ្ញើ(?P<term>របាយកា[បព]ណ៍ប្រ?ឋម)(?=.{0,24}ខ្វះ)", "របាយការណ៍បឋម", 3.5),
    (r"(?:ផ្អាក|ពន្យារ)ការ(?:ផ្ញើ|ចេញ)(?P<term>បាយការ)(?=ហូតដល់|មុន|សិន)", "របាយការណ៍", 3.5),
    (r"សុំ(?P<term>ប[ិេ]កជន)(?=ជ្រើស|បញ្ជាក់|ឆ្លើយ)", "បេក្ខជន", 3.0),
    (r"(?P<term>កែប្រាពាទិន)(?=ហើយផ្ញើ|រួចជូន)", "កែប្រតិទិន", 4.0),
    (r"(?:ពិភាក្សា|ប្រជុំ)(?:ហើយ|រួច)?(?P<term>ឯទិភាព)(?=ប្រើ|ដាក់|លើ|ថា|យក|កំណត់)",
     "ឯកភាព", 1.5),
    (r"(?:ផ្ទៀង|ធៀប|ពិភាក្សា|ប្រៀបធៀប).{0,12}(?:ហើយ|រួច)(?P<term>អា(?:ទិ|យ)ភាព)(?=ដក|រាប់|ថា|ប្រើ|យក)",
     "ឯកភាព", 2.0),
    (r"(?P<term>ធា[តទ]ុដំណើ[ងល]?)(?=ន[ិឹ]ងផែនការ.{0,25}ប្រភព)", "ធៀបតំណ", 4.5),
    (r"(?P<term>ដាក់ទោ?ង)(?=លើ(?:លទ្ធផល|ទិន្នន័យ|របាយការណ៍|តួលេខ))", "ដាក់ទង់", 2.5),
    (r"(?P<term>ទៀង)(?=ថ្ងៃយ?ផ្ទេរ)", "ផ្ទៀង", 2.0),
    (r"(?P<term>ថ្ងៃយផ្ទេរ)(?=តាម|ក្នុង|ជាមួយ|នៅ|ពី)", "ថ្ងៃផ្ទេរ", 2.5),
    (r"របាយការណ៍ថ្មី(?P<term>ឆាយ)(?=ថា|មើល)", "ឆែក", 4.0),
    (r"(?:បញ្ជាក់ពី|សួរ|ទាក់ទង|ជូនដំណឹងទៅ)(?P<term>ពា(?:ក្យ)?ជន)", "បេក្ខជន", 2.5),
    (r"(?P<term>កែ[វយ]?ប្រ[ពត]ិទិន)(?=ជូន|រួច|ហើយ|និង|ឡើង|$)", "កែប្រតិទិន", 2.5),
)


def _short_title(frames, tokens, labels, text):
    """Compare a standalone job title with the guide, never a whole answer."""
    from difflib import SequenceMatcher
    from sampheas_ai.assistant import load_assistant
    from sampheas_ai.career import matching_careers

    if not 6 <= len(text) <= 36 or re.search(r"ខ្ញុំ|ចង់|ធ្វើការ|សម្រាប់|សម្ភាស|តំណែង", text):
        return None
    roles = load_assistant().roles
    catalog = [dict(id=k, khmer=v, label=k.replace('_',' ')) for k,v in roles.items()]
    # A suffix-only match for customer service can hide a longer data role.
    # Reconsider it only when both the assistant and data sounds are present.
    matches = matching_careers(text, catalog)
    data_prefix = re.match(r"ជំនួយការទិ.{1,4}ៃសេវា", text)
    if matches and not (data_prefix and {r['id'] for r in matches} == {'customer_service'}):
        return None
    # A clearly decoded district title must not become an inventory job.
    # For a garbled data-assistant title, normalize the data syllables only
    # for comparison. The original audio still has to support the full title.
    if text.endswith("ស្រុក"):
        if not re.fullmatch(r"ជ.{2,8}ការទ[ិុ][នម]{1,3}ៃយ?ស្រុក", text):
            return None
        text = re.sub(r"ទ[ិុ][នម]{1,3}ៃយ?(?=ស្រុក$)", "ទិន្នន័យ", text)
    # A near spelling or the distinctive nasal + glide + occupational suffix
    # is required in addition to a clear acoustic edge over competing jobs.
    terms = tuple(roles.values())
    nearby = {t for t in terms if SequenceMatcher(None,text,t,autojunk=False).ratio() >= 0.75}
    if re.fullmatch(r"(?:គណនេ.{1,3}|[កគខទត].{0,3}[ណន].{0,3}[យញ]ា?)ករ(?:ណ៍)?", text):
        nearby.add(roles['accountant'])
    if not nearby:
        return None
    block = frames - frames.max(axis=1,keepdims=True)
    original = alignment_score(block, labels)
    scores = sorted((min((original - alignment_score(block, seq)) / len(seq)
                         for _,seq in paths), term)
                    for term,paths in encoded_terms(tokens, terms).items() if paths)
    if len(scores) >= 2:
        loss, title = scores[0]
        # A short final stock syllable can lose its subscript in speech.
        stock_sound = (title == roles['inventory_data_assistant'] and
                       re.fullmatch(r"ជំនួយការទិ.{1,5}ៃស(?:ទុ|ុទ្ធ)ក", text))
        margin = 1.25 if stock_sound and loss <= 2.5 else 2.0
        if title in nearby and loss <= 4.0 and scores[1][0] - loss >= margin:
            return title
    return None


def _introduced_title(frames, tokens, labels, peaks, text, bounds):
    """Score only the job between an introduction and an optional location."""
    span = re.search(r"(?:ធ្វើការជា|ធ្វើជា|ក្លាយជា|ដាក់ពាក្យជា|មុខតំណែង|សម្រាប់|សម្ភាសន៍ជា)"
                     r"(?P<job>[^។!?]{6,36}?)(?=នៅ|។|$)", text)
    if not span:
        return None
    start, end = span.span('job')
    if start not in bounds or end not in bounds:
        return None
    first, last = bounds[start], bounds[end]
    block = frames[peaks[first-1]+1:peaks[last] if last < len(peaks) else len(frames)]
    title = _short_title(block, tokens, labels[first:last], span['job'])
    if title:
        return text[:start] + title + text[end:]
    return None


def interview_suggestion(frames, tokens, labels, peaks, context):
    """Return an acoustically supported alternative for user confirmation."""
    if context not in ('career', 'behavioral'):
        return None
    text = ''.join(tokens[i] for i in labels)
    patterns = _CAREER_HINTS if context == 'career' else _BEHAVIOR_HINTS
    if context == 'career' and re.search(r'មិន|អត់|ឬ|និង|ពុំ|លែង|កុំ', text):
        return None
    bounds = {offset: i for i, offset in enumerate(accumulate((len(tokens[j]) for j in labels), initial=0))}
    changes = []
    for pattern, target, budget in patterns:
        for match in re.finditer(pattern, text):
            start, end = match.span('term')
            if start not in bounds or end not in bounds or match['term'] == target:
                continue
            if re.search(r'(?:មិន|អត់|ពុំ|កុំ|គ្មាន|ឥត)(?:បាន|ទាន់|ត្រូវ|ចង់|អាច)?$', text[:start]):
                continue
            first, last = bounds[start], bounds[end]
            block = frames[peaks[first-1]+1 if first else 0:peaks[last] if last < len(peaks) else len(frames)]
            block = block - block.max(axis=1, keepdims=True)
            greedy = alignment_score(block, labels[first:last])
            options = encoded_terms(tokens, (target,))[target]
            if any(alignment_score(block, ids) >= greedy - budget * len(ids) for _, ids in options):
                changes.append((start, end, target))
    for start, end, target in sorted(changes, reverse=True):
        text = text[:start] + target + text[end:]
    if changes:
        return text
    if context == 'career':
        return (_introduced_title(frames, tokens, labels, peaks, text, bounds)
                or _short_title(frames, tokens, labels, text))
    return None
