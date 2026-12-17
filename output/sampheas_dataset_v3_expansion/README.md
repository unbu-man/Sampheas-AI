# Sampheas-AI Khmer interview expansion

This Markdown supplement adds 12 scenarios per career for five careers already in V3. Each career has 10 practice questions and two held-out questions. The five careers cover data analysis, finance, human resources, customer-facing service, and warehouse operations.

| Career | Practice file | General | Behavioral | Technical | Held out |
| --- | --- | ---: | ---: | ---: | ---: |
| Junior Data Analyst | [Open practice](practice/junior-data-analyst.md) | 2 | 4 | 4 | 2 |
| Accountant | [Open practice](practice/accountant.md) | 2 | 4 | 4 | 2 |
| HR Assistant | [Open practice](practice/hr-assistant.md) | 2 | 4 | 4 | 2 |
| Customer Service | [Open practice](practice/customer-service.md) | 2 | 4 | 4 | 2 |
| Warehouse Assistant | [Open practice](practice/warehouse-assistant.md) | 2 | 4 | 4 | 2 |
| **Total** | | **10** | **20** | **20** | **10** |

## Practice

Every practice question has a full sample answer, one candidate reply, and Khmer feedback. The feedback uses a direct excerpt from the candidate reply. Strong examples show when to confirm a complete answer, partial examples call out a missing detail, and incorrect examples show how to correct a specific error.

Each candidate reply is labeled Strong, Partial, or Incorrect. The sample answers and scenarios are fictional.

## Held-out testing

1. Send a question from the [held-out questions](held-out/questions.md) to evaluate answer generation. For a feedback test, send the question and its candidate reply together.
2. Keep the held-out prompts and key separate from training and retrieval inputs. Use the [answer key](held-out/answer-key.md) after generation to review the sample answer, feedback example, and three criteria for each case.
3. Score the two tasks independently. A sample answer passes when it meets all three scenario criteria. A feedback reply passes when it accurately recognizes what the candidate said, addresses the essential remaining gap or error, and asks only for details the candidate has yet to provide. A complete candidate reply should get confirmation. Report the number of passes out of 10 for each task.

Each career has one behavioral and one technical held-out case. The test questions use scenario IDs ending in 201 or 202. Use the practice files for development and preserve the held-out set for measuring results.

The [Colab T4 evaluation notebook](held-out/Sampheas-AI%20Held-out%20Evaluation.ipynb) contains all 10 generated sample answers, all 10 generated feedback replies, and the per-case grading. The scored run earned one full pass for each task. In the [initial run](held-out/held-out-generated.json), 19 of 20 replies reached the token limit. The [scored replies](held-out/held-out-final-generated.json) used a longer limit and finished without truncation.
