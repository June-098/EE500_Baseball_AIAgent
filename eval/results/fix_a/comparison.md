# Fix A vs Original: 50 golden_set tasks, 3 runs each

Holistic grader (gpt-5.4, score 1-5 against the golden answer or rubric); pass = score >= 4.

| Metric | Original | Fix A | Change |
|---|---:|---:|---:|
| Accuracy, run 1 | 60.0% | 58.0% | |
| Accuracy, run 2 | 58.0% | 62.0% | |
| Accuracy, run 3 | 58.0% | 62.0% | |
| **Mean accuracy (pass@1)** | **58.7%** (sd 1.2) | **60.7%** (sd 2.3) | +2.0 pp |
| Mean score (1-5) | 3.50 | 3.53 | +0.03 |
| pass@3 | 72% | 72% | +0 pp |
| pass^3 | 44% | 46% | +2 pp |
| Tasks with changing outcome | 14 | 13 | |
| Avg turns | 2.38 | 2.19 | -0.19 |
| Avg RAG searches | 1.03 | 1.07 | +0.03 |
| Avg latency | 6.57 s | 6.23 s | -0.34 s |
| p95 latency | 9.84 s | 9.79 s | -0.05 s |
| Avg tokens | 14,699 | 16,606 | +13% |
| Errors | 0 | 0 | |

Latency for Original uses runs [1, 3]; for Fix A, runs [1, 2, 3].

## Tasks whose pass count changed

Passed in more runs: **8** tasks. Passed in fewer runs: **7** tasks.

| Task | Original | Fix A |
|---:|:---:|:---:|
| 5 | PPP | FPP |
| 6 | FPP | FFF |
| 7 | PFP | FFP |
| 10 | PPP | PPF |
| 11 | FFP | PPP |
| 12 | PFP | PPP |
| 13 | PPF | PPP |
| 15 | FFF | FPP |
| 18 | FFF | FFP |
| 20 | PFF | FPP |
| 28 | PPF | FFF |
| 36 | FFF | FPP |
| 41 | FFP | PPP |
| 47 | FPF | FFF |
| 48 | PPP | PFP |

Two-sided sign test over the 15 changed tasks: p = 1.000.
