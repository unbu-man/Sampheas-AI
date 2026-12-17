# Sampheas-AI · Gemma 4 E4B on Colab T4

## Did the coach reach 90%?

The target was 46 full passes on 51 new Khmer replies. The tuned system earned **35/51 (68.6%)**. The original model with the same rules earned **34/51 (66.7%)**.

| Test | Base | Tuned |
|:--|--:|--:|
| All 17 careers | 34/51 (66.7%) | 35/51 (68.6%) |
| Correct answers | 14/17 (82.4%) | 14/17 (82.4%) |
| Partial answers | 10/17 (58.8%) | 10/17 (58.8%) |
| Wrong answers | 10/17 (58.8%) | 11/17 (64.7%) |
| Prompts absent from adapter training | 26/36 (72.2%) | 26/36 (72.2%) |
| General questions | 7/9 (77.8%) | 7/9 (77.8%) |
| Behavioral questions | 14/21 (66.7%) | 15/21 (71.4%) |
| Technical questions | 13/21 (61.9%) | 13/21 (61.9%) |

The 51 synthetic replies cover one correct, one partial and one wrong answer for each of 17 careers. They reuse questions from the earlier benchmark. Five questions occur in the original training set with different answers. All 51 replies differ from the training answers. We froze the replies and criteria before either test and withheld the answer key from inference. The count of strings checked for exact matches in prior project samples after normalization was 643.

A single reviewer scored the displayed coaching against each case's expected behavior. The reviewer saw which model produced the reply. Full credit requires accurate recognition, correction of errors and coverage of the key gaps without repeating requests. A helpful first follow-up can still fall short if the rubric requires another step. A content pass does not certify language quality. The system includes rule-generated feedback. Of 51 results, 5 base and 5 tuned results used the rules as the final source. The text changed on 13 replies. Identical feedback retained its original score. These results apply to this sample only.

## Training

We started from the same 4-bit checkpoint, `unsloth/gemma-4-E4B-it-unsloth-bnb-4bit`, revision `6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2`. We initialized a new LoRA adapter and trained 950,272 parameters in the attention query and output projections in the last 12 text layers. We used rank 8, alpha 16 and AdamW with a learning rate of 0.00008. We included only the reference feedback and end marker in the loss.

We retained 35 examples, added 37 covering 18 workplace situations, and ran two epochs of 36 updates each. Every training loss point averages two replies. Validation loss averages the loss over all target tokens in the same six validation examples every nine updates. The selected update was 72 with validation loss 1.46407. The adapter SHA-256 is `3909d48edbcc125360496cdd60d4a8bb620dd0a21ea90d33f64902236e51f035`. The original Gemma weights are required separately.

The seven free-text examples were used in the first round. They show changes in behavior without the interview rules and are separate from the 51 fresh answers. The earlier mistakes informed the new examples. These seven cases are a repeat test.

## Reproduction

Colab CLI ran the scripts on a Tesla T4. This notebook assembles the saved measurements and responses. For an independent run set RUN_AGAIN to True on a fresh T4 runtime only. The setup removes an incompatible optional torchao version on that temporary machine. It downloads the pinned model and executes the baseline, trainer and tuned tests in separate processes. Results go to `/content/sampheas_gemma_feedback`. The original data and ratings below stay fixed. Review new outputs before reporting any new score.

In the local archive, `python verify.py` validates the saved records and recalculates the 51-case scores. `python plot_feedback_losses.py` replots the recorded history using Matplotlib. The checkpoint is an experimental adapter. The demo configuration has not changed.
