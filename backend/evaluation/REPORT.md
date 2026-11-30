# Evaluation Results

## Recorded full run

The latest complete local run compared the basic and adaptive prompts on 18
cases (36 generations) using Groq model `openai/gpt-oss-120b`. The averages
below are observations from this run, not guarantees about other runs or
models.

| Metric | Basic | Adaptive |
| --- | ---: | ---: |
| Average latency | 8.85 s | 11.15 s |
| Average prompt tokens | 87.00 | 526.67 |
| Average output tokens | 3,950.33 | 2,935.78 |
| Concept coverage | 100.00% | 100.00% |
| Readability (Flesch reading ease) | 41.57 | 43.98 |
| Difficulty-cue alignment | 44.44% | 66.67% |
| Formula coverage | 86.11% | 91.67% |

Concept, formula, and difficulty-alignment scores are automatic metrics; they
do not establish technical correctness. Correctness remains unscored pending
blinded human review. The annotation CSV is a template and must be completed
by reviewers before correctness results can be reported.

Raw generation outputs and per-run CSVs/charts are created under
`evaluation/results/` and are intentionally excluded from Git. Reproduce the
experiment using the instructions in [`README.md`](README.md).
