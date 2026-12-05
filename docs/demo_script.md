# Presenter script

**Opening, 15 seconds.** Open Overview. “Mentalist tests whether vision models can verify two printed sources. A false match means a known discrepancy was accepted.” Point at the empty metrics or previously recorded live results.

**Generate, 30 seconds.** In Dataset Studio, choose 20 base scenarios, seed 42 and mixed difficulty. Include names, strengths, visibility and counterfactual pairs. Generate. Show that the gallery contains images created in this run.

**Inspect, 25 seconds.** Open a readable case. Compare the printed fields, then reveal the answer key. Open a visibility case and highlight the covered required field. Explain why mild blur alone never assigns UNREADABLE.

**Evaluate, 30 seconds plus provider latency.** Choose a configured provider, five questions and zero retries. Start the evaluation and point to measured progress. With no credentials, show the disabled control and the setup diagnostics. Keep empirical findings unavailable in an offline demo.

**Investigate, 30 seconds.** Follow a recorded decision into Failure Explorer. Read the question, the two values and the model's actual explanation. If no errors occurred, show the recorded outcomes and demonstrate the deliberate answer-key mutation test from the test suite.

**Compare, 25 seconds.** Open both members of a counterfactual. Identify the changed field and read both expected decisions. To demonstrate paired model analysis, run two providers on the same saved IDs and select their runs in Model Comparison.

**Export, 15 seconds.** Download the dataset ZIP and the run report from Reports. Show the seed and run settings. End with the research disclaimer and the limits of synthetic templates.
