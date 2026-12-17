# How Group 6 trained and tested Sampheas-AI

The text interviewer can use **Gemma 4 E4B with a Round 2 LoRA adapter** on Colab. The local voice interviewer uses Khmer speech recognition, question-specific rules and speech synthesis. The local Docker demo defaults to rules. Always check the active mode before attributing a result to Gemma.

[Run commands](COMMANDS.md) · [Training notebook](output/gemma_round2/Gemma-T4-Round-2.ipynb) · [170-case notebook](output/holdout170/Sampheas-AI-170.ipynb) · [Voice test report](output/voice30/test-report.md)

## 1. Prepare and separate the data

| Material | What it was used for |
| --- | --- |
| Original 1,000,000-row synthetic CSV | Early data audit and model experiments. The raw file stays local. [Preprocessing](data-preprocessing.ipynb) normalizes Unicode, masks numbers in question families and assigns whole families to a split. The [saved manifest](output/prepared_full/manifest.json) records 790,942 training, 96,491 validation and 112,567 test rows. |
| [Round 2 training examples](output/gemma_round2/Khmer-training.md) | Each example pairs a career, interview question and candidate reply with desired Khmer feedback. The original 35 examples plus 37 additions across 18 situations make 72 training examples. Six other examples guide checkpoint selection. Seven are used for direct feedback comparisons. |
| [Practice bank](output/voice30/Sampheas-510-Questions.md) | The later expansion has 30 questions per career. Each career gets eight general, eight behavioral and fourteen technical prompts. The demo loads these at runtime. The saved adapter predates the expansion. |
| [51 replies](output/gemma_round2/comparison.json) and [170 cases](output/holdout170/cases.json) | Separate evaluations with different inputs, tasks and scoring. Keep the expected answers away from the inference worker. |

The Round 2 split was 72/6/7, about 84.7%/7.1%/8.2%. The preparation code normalizes comparison strings, checks that scenario families, questions and candidate answers do not overlap between splits, and records a SHA-256 digest per split. This catches exact normalized overlaps. A human still needs to look for paraphrases.

The Git copy includes the earlier worker and case list needed to reconstruct the split. The preparation script reads the earlier examples and uses the case list for career names. It reads the separate 51-case key to check for overlap. Run the following in a disposable clone if you want to reconstruct the frozen data. It rewrites split files and the worker.

```sh
(cd output/gemma_round2 && python3 -B prepare_training.py)
python3 -B demo.py check
git diff -- output/gemma_round2
```

The archived root notebooks describe earlier experiments. Use the Round 2 notebook and [training worker](output/gemma_round2/train.py) for the final Gemma run. The app and the Round 2 preparation work without the large raw CSV. To repeat the original audit separately, put `Sampheas_AI_Khmer_QA_Combined_Clean.csv` at the project root or set `SAMPHEAS_CSV` for the preprocessing notebook. Use a new `SAMPHEAS_PREPARED` directory so the original manifest stays intact.

## 2. Fine-tune the feedback adapter

The training worker loaded the pretrained checkpoint `unsloth/gemma-4-E4B-it-unsloth-bnb-4bit` at revision `6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2` on a Tesla T4. The base weights stayed frozen. The worker initialized a new low-rank adapter in the query and output projections of the last 12 text layers. This trained 950,272 parameters. Inference requires the pinned base model and [adapter](output/gemma_round2/gemma-feedback-adapter/).

| Setting | Saved run |
| --- | --- |
| Quantization and computation | 4-bit NF4 with float16 computation |
| LoRA | Rank 8, alpha 16, dropout 0 |
| Optimizer | AdamW, learning rate 0.00008, gradient norm clipped to 1 |
| Examples | Maximum 896 tokens per complete example, seed 42 |
| Schedule | Two epochs, two replies per update, 36 updates per epoch |
| Validation | Step 0 and every nine updates, using the same six examples |

The prompt includes the role, interview question and candidate's answer. The loss includes only reference feedback tokens and the end marker. Each training point averages two replies. Validation averages over all target tokens in six examples. The trainer saves the best adapter whenever validation improves, then reloads it for the seven direct comparisons.

![Recorded training and validation loss on the T4](output/gemma_round2/gemma-feedback-training-validation-loss.png)

Mean training loss went from 2.4908 in epoch one to 1.7358 in epoch two. Validation fell from 2.7777 at step zero to 1.7260 at step 36 and **1.4641 at step 72**, the best measured checkpoint. Six validation examples give limited evidence about generalization. Loss measures the fit to reference text. It cannot tell whether the interviewer caught a wrong answer or repeated a request.

## 3. Verify a saved run or launch a new one

From the repository root with Python 3.11 or 3.12 and Docker Compose installed, verify the saved artifacts offline. The two review scripts regenerate local summaries from stored decisions.

```sh
python3 -B demo.py check
python3 -B demo.py scores
(cd output/gemma_round2 && python3 -B verify.py)
(cd output/holdout170 && python3 -B validate.py)
```

The graph comes from [the recorded history](output/gemma_round2/feedback-results.json). With Matplotlib installed, run `python3 output/gemma_round2/plot_feedback_losses.py` to redraw it. The [Colab instructions](COMMANDS.md) cover login and setup. These optional commands consume T4 quota.

| Command | What happens |
| --- | --- |
| `python3 demo.py train` | Starts a new T4, fits a new adapter, checks seven paired replies and downloads metrics, adapter and plot to a new folder under `output/runs/`. |
| `python3 demo.py evaluate` | Replays the archived 170 inputs with the frozen benchmark code and archived adapter. Saves 340 raw outputs. Score newly generated replies separately. |
| `python3 demo.py colab` | Runs the text interview with Docker on the Mac and the pinned adapter on Colab. Guided answers go to Colab. Use practice data. |
| `python3 demo.py verify` | Checks the running bridge and checkpoint in a second terminal. |

**Running train and then evaluate will still evaluate the archived adapter.** To compare a new adapter, create a versioned copy of the evaluation worker and input bundle, replace the adapter and pinned digest in that copy, and record new input, worker and bundle hashes. Keep the original model, rubrics, prompts and grading criteria constant for a paired comparison. Use fresh cases for the final decision. Keep archived results unchanged.

## 4. Understand the different scores

| Test | Result | Interpretation |
| --- | --- | --- |
| [51 Khmer replies](output/gemma_round2/README.md) | Base 34/51 (66.7%), tuned 35/51 (68.6%) | Same rules, one additional pass after fine-tuning. On the 36 replies whose questions were absent from training, both scored 26/36. |
| [170 mixed text cases](output/holdout170/README.md) | Rules 118/170 (69.4%), previous system 133/170 (78.2%), updated system 155/170 (91.2%) | Same adapter across system revisions. Career matching and feedback checks also changed. Excluding three passing answers with Thai script gives 152/170 (89.4%). |
| [Synthetic speech](output/voice30/test-report.md) | 14/17 alternate technical and 14/17 behavioral, combined 28/34 (82.4%) | One synthesized voice. Each pass requires credit for the right step and a question about the missing step. |

The 170-case study used one unblinded AI reviewer for free text and automated checks for other cases. It includes career matching and saved chatbot answers. Only 80 of the 102 interview cases used Gemma as the upstream grader. The 91.2% score applies to this saved mixed benchmark. It cannot be used as a general accuracy estimate for the model or for real speech.

## 5. Diagnose a failure before changing the model

| Symptom | Check | Repair and retest |
| --- | --- | --- |
| A typo picks a shorter career | Compare the normalized full title and aliases in [career.py](sampheas_ai/career.py). The fuzzy matcher uses SequenceMatcher, a 0.875 minimum score and a gap under 0.05 to keep close alternatives. | Add a confirmed alias or improve phrase boundaries. Ask for clarification when roles compete. Include near-neighbor roles and unsupported jobs in regression tests. Spelling cases improved from 3/17 to 17/17 on the saved comparison. |
| Feedback repeats a step | Read the candidate quote, matched checks and remaining checks together. | For a warehouse answer that already separates damaged goods and reports them, ask about the receiving document. Test each omission separately, then combine the first reply and follow-up. See [voice tests](tests/test_voice_rotation.py). |
| A wrong answer gets credit | Inspect the exact evidence, values, negation and any conflicting actions. | If the rubric requires 10, the number 8 alone cannot satisfy it. Check both a wrong answer and a self-correction. Keep a targeted rule for a known factual error. |
| A behavioral reply sounds generic | Check whether the feedback identifies the candidate's own action, outcome and missing evidence. | Add contrasting replies to the same scenario. Credit steps already stated. Ask about one missing action or result. Keep the entire scenario family in one split. |
| Voice repeats something a person said | Compare the original transcript with the spoken script and run that script as text. | If the text passes, review recognition first. Preserve the raw transcript, offer confirmation and test new speakers. All 34 alternate text scripts passed while six audio cases missed a step. |
| Loss drops but real answers remain poor | Compare incorrect, partial and complete replies separately. Look for rule fallback, unsafe credit and language errors. | Keep the best validation checkpoint, add reviewed counterexamples and test on unseen scenarios before spending more GPU time. |

For the next round, prioritize novel chatbot scenarios (10/17), behavioral feedback (14/17) and mistakes on unsafe additions (15/17). Preserve a separate test set. Collect only consented examples, remove personal details and have a Khmer speaker review each correction. A feedback button records a review item. It never retrains Gemma automatically. Promote a new checkpoint only after reviewing gains, regressions, safety and Khmer quality.

## 6. Recover from common run errors

- **Compose cannot find a configuration.** Run from the folder containing `compose.yaml` and `demo.py`. Use `docker compose config --quiet` before starting Docker.
- **An adapter or split hash fails.** Check that the full matching release was extracted. Restore the verified files from that release. Never change a digest just to silence a failed check.
- **Colab has no T4 or the session ends.** Check `colab sessions` and the newest `output/runs/` directory. The launcher tries to retrieve partial progress before stopping its own session. A progress JSON file alone cannot resume optimizer state. The trainer can resume when a matching full checkpoint still exists on the runtime.
- **No speech or missing speech dependencies.** Follow the [local voice setup](README.md#khmer-voice-interview), check the microphone meter and browser permission, then compare an unedited transcript with a typed answer.
