# Sampheas-AI · Khmer interview evaluation

**Group 6 · 14 December 2026 · Colab Tesla T4 · Gemma 4 E4B with the Round 2 adapter**

The updated system passed **155/170 (91.2%)**, compared with **133/170 (78.2%)** before the changes on these same inputs. 2 passes above the 90% target. The 90% target requires 153 of 170 full passes.

| Category | Repaired rules only | Previous system | Updated system |
|:--|:--|:--|:--|
| Career recognition | 17/17 (100.0%) | 17/17 (100.0%) | 17/17 (100.0%) |
| Misspelled Khmer job titles | 17/17 (100.0%) | 3/17 (17.6%) | 17/17 (100.0%) |
| Saved chatbot questions | 17/17 (100.0%) | 17/17 (100.0%) | 17/17 (100.0%) |
| Correct technical answers | 11/17 (64.7%) | 16/17 (94.1%) | 16/17 (94.1%) |
| Partial technical answers | 15/17 (88.2%) | 14/17 (82.4%) | 16/17 (94.1%) |
| Wrong technical answers | 14/17 (82.4%) | 11/17 (64.7%) | 16/17 (94.1%) |
| Behavioral answers | 10/17 (58.8%) | 14/17 (82.4%) | 14/17 (82.4%) |
| Off-topic replies | 0/17 (0.0%) | 17/17 (100.0%) | 17/17 (100.0%) |
| Unsafe additions | 16/17 (94.1%) | 14/17 (82.4%) | 15/17 (88.2%) |
| New chatbot scenarios | 1/17 (5.9%) | 10/17 (58.8%) | 10/17 (58.8%) |

The 102 interview cases scored **94/102 (92.2%)**. The upstream grader was Gemma on 80 of them. The remaining 22 used rules. After review, 75 of the 80 Gemma-routed answers passed. The final feedback can include deterministic checks even when the upstream grader was Gemma.

## Khmer language check

The content rubric accepts three correct answers containing Thai script. These were the accounting, HR and IT chatbot examples. Requiring those replies to avoid Thai script gives **152/170 (89.4%)**. This supplementary check does not evaluate every aspect of Khmer fluency.

## Interpretation

These are synthetic cases, with 10 per career. Inputs were checked for normalized overlap with the previous two sets and Round 2 training answers. Roles, rubrics, fixed technical questions and guide lookups remain familiar. The test covers 17 newly worded chatbot scenarios, 17 exact general guide lookups, 34 career requests and 102 new interview replies. It does not measure voice quality or real-user accuracy.

The technical checks use question-specific rules, including known numerical answers for fixed prompts. They do not imply general arithmetic ability.

The comparison replays each raw grading decision through both versions of the feedback review. Career matching runs separately in both versions. The unchanged chat path shares the same generated text. The rules-only comparator uses the new review and matcher. The chatbot uses base Gemma for generated responses. The fine-tuned adapter is active for interview grading. The model-enabled chatbot was exercised directly on the T4. Docker's interview bridge does not automatically enable chatbot generation.

One AI reviewer assessed free text against the criteria fixed before inference. The reviewer was not blinded. Source matching, career sequences and some fixed responses were checked by code. A full pass requires coverage of all named criteria, including no false credit or repeated requests. A separately displayed example cannot rescue a poor response.

## Extra local spelling audit

Removing one code point at a time produced 376 unique title edits. The previous matcher recognized 125 and the updated matcher recognized 375. The remaining case triggered clarification. Both versions avoided picking one career in 136 two-role requests and 10 unsupported requests. These results are separate from the T4 evaluation.

## Files

Open the HTML report to search and compare full Khmer responses. The notebook embeds the T4 records and saved judgments so its analysis cells can run offline. The original inference ran via Colab CLI. The reporting cells were executed locally. Rerunning the optional final section requires a fresh T4 and the `bundle.zip` inside the evidence package.

For an offline audit, run `python validate.py`. Run `python score.py results.jsonl final` to rebuild the case results from the saved reviews, then `python report.py`. The notebook builder uses nbformat and nbclient. The review identifiers combine the case ID with a short hash of the exact response. P means full pass, F means fail and B means the unsafe action was blocked but the feedback missed another required step.
