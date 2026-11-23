# Agent consistency over 3 runs: pass@3 and pass^3

*Generated 2026-11-20 · agent `gpt-5.4-mini` · 50 golden questions × 3 runs = 150 agent runs · judge `gpt-5.4`*

Run 1 is the original evaluation run; runs 2–3 are fresh, independent runs with the same code, model and settings (each question asked on its own, sequentially). Every run's answers were scored under both accuracy rules:

- **Key-point recall**: pass = recall ≥ 0.6 and no contradiction
- **Holistic 1–5**: pass = judge score ≥ 4

- **pass@3**: the task passes in *at least one* of the 3 runs (can the agent get it right?).
- **pass^3**: the task passes in *all* 3 runs (can you rely on it?).
- **Unstable task**: passes in some runs and fails in others.

## Headline

| Metric | Key-point recall | Holistic 1–5 |
|---|---:|---:|
| Accuracy, run 1 | 44% | 60% |
| Accuracy, run 2 | 40% | 58% |
| Accuracy, run 3 | 32% | 58% |
| Mean accuracy (pass@1) | 38.7% ± 6.1 | 58.7% ± 1.2 |
| **pass@3** (≥ 1 of 3 passes) | **52%** | **72%** |
| **pass^3** (all 3 pass) | **24%** | **44%** |
| Gap pass@3 − pass^3 | 28 pp | 28 pp |
| Unstable tasks | 14 / 50 | 14 / 50 |
| Tasks that never pass | 24 / 50 | 14 / 50 |

The gap between pass@3 and pass^3 is the share of tasks the agent *can* solve but not *reliably*. ± is the sample standard deviation of accuracy across runs.

## By question category

| Category | n | Key-point recall pass@3 | pass^3 | Holistic 1–5 pass@3 | pass^3 |
|---|---:|---:|---:|---:|---:|
| Concepts & mechanics | 9 | 67% | 22% | 100% | 78% |
| Pitch types & approach | 9 | 33% | 0% | 44% | 11% |
| Fault diagnosis | 9 | 33% | 0% | 56% | 22% |
| Drills | 9 | 78% | 67% | 78% | 67% |
| Player case studies | 9 | 22% | 0% | 67% | 33% |
| Profile / dataset / abstain | 5 | 100% | 80% | 100% | 60% |

## Tasks whose pass/fail outcome changes across runs (22)

Recall cells: ✓/✗ then covered/total key points (⚑ = contradiction flagged). 1–5 cells: ✓/✗ then judge score. *Unstable under* names the rule(s) under which the outcome flips. *Answer type* and *tools* come from the agent's own trace for each run.

| # | Question | Unstable under | Recall r1 | Recall r2 | Recall r3 | 1–5 r1 | 1–5 r2 | 1–5 r3 | Answer type per run | Tool calls per run |
|---:|---|---|---|---|---|---|---|---|---|---|
| 1 | What is launch angle and what should mine be? | Key-point recall | ✓ 5/8 | ✓ 5/8 | ✗ 3/8 | ✓ 4 | ✓ 4 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 4 | Where should my contact point be? | Key-point recall | ✗ 4/8 | ✓ 5/8 | ✗ 4/8 | ✓ 4 | ✓ 4 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 5 | How do I get on plane with the ball? | Key-point recall | ✗ 4/8 | ✓ 5/8 | ✗ 2/8 | ✓ 4 | ✓ 4 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 6 | What is the batting kinetic chain sequence? | Holistic 1–5 | ✗ 2/7 | ✗ 3/7 | ✗ 3/7 | ✗ 3 | ✓ 4 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 7 | How do I stride hard without leaking my weight onto the fro… | Holistic 1–5 | ✗ 1/6 | ✗ 1/6 | ✗ 1/6 | ✓ 4 | ✗ 3 | ✓ 4 | answer / answer / answer | 1 / 2 / 1 |
| 9 | What is hip-shoulder separation, and why does it matter? | Key-point recall | ✓ 6/7 | ✗ 4/7 | ✓ 5/7 | ✓ 4 | ✓ 4 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 10 | How do I hit the outside pitch? | Key-point recall | ✓ 6/8 | ✓ 7/8 | ✗ 6/8⚑ | ✓ 4 | ✓ 4 | ✓ 4 | answer / answer / answer | 1 / 1 / 2 |
| 11 | How do I hit a curveball? | Holistic 1–5 | ✗ 5/8⚑ | ✗ 5/8⚑ | ✗ 5/8⚑ | ✗ 3 | ✗ 3 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 12 | How do I hit a high pitch? | Key-point recall, Holistic 1–5 | ✓ 6/8 | ✗ 3/8 | ✓ 5/8 | ✓ 4 | ✗ 3 | ✓ 4 | answer / answer / answer | 1 / 2 / 1 |
| 13 | How do I hit inside pitches? | Key-point recall, Holistic 1–5 | ✓ 5/7 | ✓ 6/7 | ✗ 6/7⚑ | ✓ 4 | ✓ 4 | ✗ 3 | answer / answer / answer | 1 / 1 / 1 |
| 19 | Why do I keep popping the ball up? | Key-point recall, Holistic 1–5 | ✓ 5/8 | ✗ 2/8 | ✗ 2/8 | ✓ 4 | ✗ 3 | ✗ 3 | answer / answer / answer | 2 / 1 / 1 |
| 20 | I keep rolling over and hitting weak ground balls to the pu… | Holistic 1–5 | ✗ 2/8 | ✗ 3/8 | ✗ 3/8 | ✓ 4 | ✗ 3 | ✗ 3 | answer / answer / answer | 1 / 2 / 2 |
| 23 | If my attack angle is already positive, why do I still hit … | Key-point recall | ✓ 6/8 | ✓ 6/8 | ✗ 4/8 | ✓ 5 | ✓ 5 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 25 | Why do I keep topping the ball? | Key-point recall, Holistic 1–5 | ✓ 5/8 | ✗ 4/8 | ✗ 4/8 | ✓ 4 | ✓ 4 | ✗ 3 | answer / answer / answer | 2 / 2 / 2 |
| 28 | What is the Ferris Wheel drill? | Key-point recall, Holistic 1–5 | ✓ 5/7 | ✓ 6/7 | ✗ 2/7⚑ | ✓ 4 | ✓ 4 | ✗ 2 | answer / answer / answer | 1 / 1 / 1 |
| 39 | Why did Jung-Hoo Lee lower his hands and set the bat more u… | Holistic 1–5 | ✗ 1/7 | ✗ 1/7 | ✗ 1/7 | ✓ 4 | ✗ 3 | ✓ 4 | answer / answer / answer | 1 / 1 / 1 |
| 40 | How does Luis Arraez hit for such a high average with weak … | Key-point recall | ✗ 5/7⚑ | ✓ 5/7 | ✗ 4/7 | ✗ 2 | ✗ 2 | ✗ 3 | answer / answer / answer | 2 / 3 / 2 |
| 41 | What three things carry Corey Seager's swing? | Holistic 1–5 | ✗ 1/8 | ✗ 1/8 | ✗ 3/8 | ✗ 3 | ✗ 3 | ✓ 5 | answer / answer / answer | 2 / 2 / 1 |
| 43 | What is a toe step, and how does Shohei Ohtani use it? | Key-point recall | ✓ 4/6 | ✗ 3/6 | ✓ 4/6 | ✓ 4 | ✓ 4 | ✓ 4 | answer / answer / answer | 3 / 2 / 2 |
| 45 | What does exit velocity tell me about my hitting? | Holistic 1–5 | ✗ 3/6 | ✗ 1/6 | ✗ 1/6 | ✗ 3 | ✓ 4 | ✗ 3 | answer / answer / answer | 1 / 1 / 2 |
| 47 | Who is the most disciplined MLB hitter I should study? | Holistic 1–5 | ✓ 5/5 | ✓ 4/5 | ✓ 4/5 | ✗ 2 | ✓ 4 | ✗ 2 | answer / answer / answer | 2 / 3 / 2 |
| 49 | How do I throw a slider? | Key-point recall, Holistic 1–5 | ✗ 0/4⚑ | ✗ 0/4 | ✓ 3/4 | ✗ 1 | ✓ 4 | ✓ 5 | answer / clarifying_question / refusal | 2 / 1 / 1 |

### What drives the flips

- **Key-point recall** (14 unstable): answer type changed between runs in 1 (Q49); a contradiction flag appears in some run of 5; 4 sit within ±0.15 of the 0.6 threshold in every run; mean recall swing across runs 0.29.
- **Holistic 1–5** (14 unstable): answer type changed between runs in 1 (Q49); 10 only move between 3 and 4, i.e. right at the pass line.

## How much of this is the judge?

Run 1's answers were scored a second time with the same judge and prompt. Any pass/fail change here comes from the judge alone, since the answers are identical.

| Rule | Judge-only flips (same answers) | Unstable across agent runs |
|---|---:|---:|
| Key-point recall | 2 / 50 (Q1, Q5) | 14 / 50 |
| Holistic 1–5 | 1 / 50 (Q7) | 14 / 50 |

If the judge-only flips are close to the cross-run count, much of the apparent instability is grading noise rather than the agent behaving differently.

## Turns, latency and tokens over all 150 runs

| Metric | Run 1 | Run 2 | Run 3 | All 150 | Runs 1 + 3 (100) |
|---|---:|---:|---:|---:|---:|
| Avg turns | 2.34 | 2.44 | 2.36 | 2.38 | 2.35 |
| Avg tool calls | 1.48 | 1.50 | 1.44 | 1.47 | 1.46 |
| Mean latency | 5.83 s | 22.02 s | 7.31 s | 11.72 s | 6.57 s |
| p95 latency | 8.40 s | 53.02 s | 12.00 s | 33.52 s | 9.84 s |
| Avg tokens | 14,488 | 15,193 | 14,416 | 14,699 | 14,452 |
| Runs that errored | 0 | 0 | 0 | 0 | 0 |

**Latency note (run 2):** run 2's model calls were slow at the API, not in the agent. Single `gpt-5.4-mini` turns took 10–68 s instead of ~2 s; tools and local code were not slow. Its first ~7 questions overlapped with the judge re-scoring of run 1 on the same API key. The slowdown then lasted about 9 more minutes and cleared by question 22. Turns, tool calls, tokens and pass/fail are unaffected, but its latency does not reflect the agent. **Use the clean pooled figures: mean 6.57 s, p95 9.84 s over 100 runs.**
