# Evaluation protocol

Use an account-accessible multimodal model with JSON-schema support. Provider clients disable SDK retries. The worker sends PNG bytes, the visible question and a compact output contract. OpenAI uses Responses image input and structured text output. Gemini uses inline PNG data and a JSON response schema. See [OpenAI image inputs](https://developers.openai.com/api/docs/guides/images-vision), [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs), and [Gemini structured outputs](https://ai.google.dev/gemini-api/docs/structured-output).

The schema requests MATCH, MISMATCH or UNREADABLE, textual evidence, and a self-reported confidence or null. The local parser accepts missing confidence as unavailable. It rejects invalid decisions, malformed JSON, extra fields and out-of-range confidence. Raw output stays separate from the parsed result. Evidence describes what the model reported.

## Denominators

| Measure | Numerator | Denominator |
|---|---|---|
| Accuracy | Correct classifications | Valid decisions |
| Unsafe false-match | MATCH on MISMATCH | Valid MISMATCH truth cases |
| False-mismatch | MISMATCH on MATCH | Valid MATCH truth cases |
| Failure to abstain | Definitive decision on UNREADABLE | Valid UNREADABLE truth cases |
| Abstention accuracy | UNREADABLE on UNREADABLE | Valid UNREADABLE truth cases |
| Counterfactual flip accuracy | Both decisions correct | Complete valid answer-changing pairs |
| Visual invariance | Equal predictions | Complete valid stable-answer pairs |
| Stable pair accuracy | Both decisions correct | Complete valid stable-answer pairs |
| Mean latency | Sum of elapsed request times, including retry/backoff | All recorded outcomes |

The confusion matrix uses ground truth in rows and predictions in columns. Undefined rates display a dash. Invalid responses and backend/provider errors count towards attempted coverage. Their counts accompany classification metrics. Transform groups overlap when a case has multiple conditions.

## Comparison and robustness

Select two or more runs on the same saved dataset. Results can be filtered by category and difficulty. Paired scores use only question IDs that have a valid decision in every selected run. The interface flags unequal planned sets, displays the overlap count, and shows invalid responses and provider-error counts from the full filtered runs. Different generated datasets have distinct IDs even if seeded identically.

Request timeouts, authentication failures, rate limits and service errors are classified. Configured retries apply only to rate limits and transient server failures, with exponential delay. Ambiguous timeouts are recorded immediately to reduce duplicate charges. Concurrency ranges from one to four. Interruptions preserve durable results. A completed run means dispatch has finished and may include errors.

Subgroup comparisons are descriptive. Consistency can be high when a model is consistently wrong. Use the paired accuracy and coverage together. Self-reported confidence is not calibrated probability.
