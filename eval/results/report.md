# Agent vs. non-agentic baseline: evaluation report

*Generated 2026-11-20 · 50 golden questions (`eval/golden_set.jsonl`) · 1 run per question, sequential*

## Setup

| | Agent | Baseline |
|---|---|---|
| System | ReAct agent (`src/agent.py`): RAG + Savant tools, `submit_answer` validation, ≤1 revision | Single chat call, coach system prompt, no tools / no RAG |
| Model | `gpt-5.4-mini` | `gpt-4.1-mini` (temperature 0.2) |
| Accuracy judge | `gpt-5.4`, 1–5 score vs. golden reference; pass = score ≥ 4 | same |

References: 46 questions use the coach-written answers in `golden_questions_english_qa_V2.md`; Q46–48 and Q50 use expected-behavior rubrics in `eval/rubrics.json` (Q49 maps to the V2 abstain answer).

Token counts come from the API's `usage` field; the accuracy judge's own tokens and time are excluded.

## Headline metrics

| Metric | Agent | Baseline | Δ (agent − baseline) |
|---|---:|---:|---:|
| **Accuracy** (% scored ≥ 4) | 60.00% | 10.00% | +50.00 pp |
| Mean judge score (1–5) | 3.48 | 2.58 | +0.90 |
| **Avg turns** (model calls in the loop) | 2.34 | 1.00 | +1.34 |
| Avg tool calls | 1.48 | 0.00 | +1.48 |
| Mean latency | 5.83 s | 2.84 s | +2.99 s |
| p50 latency | 5.28 s | 2.72 s | +2.56 s |
| **p95 latency** | 8.40 s | 4.59 s | +3.81 s |
| **Avg tokens** per question (prompt + completion) | 14,488 | 331 | +14,157 |
| — avg prompt tokens | 13,678 | 42 | +13,636 |
| — avg completion tokens | 811 | 288 | +523 |
| — avg embedding tokens (RAG queries) | 21 | 0 | +21 |
| Runs that errored | 0 | 0 | +0 |

Cost of the agent loop: **44×** the tokens and **1.8×** the p95 latency of the baseline.

## Score distribution

| Score | Agent | Baseline |
|---:|---:|---:|
| 5 | 4 | 0 |
| 4 | 26 | 5 |
| 3 | 13 | 23 |
| 2 | 4 | 18 |
| 1 | 3 | 4 |

## Accuracy by question category

| Category | n | Agent acc. | Baseline acc. | Agent mean score | Baseline mean score |
|---|---:|---:|---:|---:|---:|
| Concepts & mechanics | 9 | 89% | 22% | 3.89 | 3.11 |
| Pitch types & approach | 9 | 33% | 11% | 3.22 | 2.78 |
| Fault diagnosis | 9 | 56% | 0% | 3.56 | 2.44 |
| Drills | 9 | 78% | 11% | 3.89 | 2.22 |
| Player case studies | 9 | 44% | 0% | 2.89 | 2.67 |
| Profile / dataset / abstain | 5 | 60% | 20% | 3.40 | 2.00 |

## Where the agent's time and tokens go

| Component (mean per question) | Seconds | Share |
|---|---:|---:|
| ReAct model turns (`gpt-5.4-mini`) | 4.10 | 70% |
| Validator's claim-check LLM call | 1.46 | 25% |
| Query embeddings | 0.26 | 5% |
| Local tools, validation code, rendering | 0.01 | 0% |

- Validator claim-check uses on average **3,195** of the 14,488 tokens per question.
- Tool calls: `RAG_Retrieval` ×54, `get_player_metrics` ×9, `find_reference_player` ×4, `get_bat_tracking_metrics` ×4, `validate_response` ×3.
- Answers revised after a failed validation: **3/50**; answers delivered with unresolved error-severity validation issues: **2/50**.

## Per-question results

*Accuracy cells: judge score 1–5; ⚠ below pass.*

| # | Question | Agent | Baseline | Agent turns | Agent tools | Agent s | Base s | Agent tok | Base tok |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | What is launch angle and what should mine be? | 4 | 3 ⚠ | 2 | 1 | 5.7 | 3.0 | 10,634 | 379 |
| 2 | What is attack angle and how is it different from launch angle? | 4 | 4 | 2 | 1 | 4.2 | 2.5 | 10,105 | 323 |
| 3 | How should I load my hips before the swing? | 4 | 3 ⚠ | 2 | 1 | 5.0 | 2.3 | 13,874 | 278 |
| 4 | Where should my contact point be? | 4 | 2 ⚠ | 2 | 1 | 4.4 | 2.7 | 9,693 | 299 |
| 5 | How do I get on plane with the ball? | 4 | 3 ⚠ | 2 | 1 | 4.7 | 4.4 | 10,506 | 370 |
| 6 | What is the batting kinetic chain sequence? | 3 ⚠ | 4 | 2 | 1 | 4.7 | 2.9 | 12,504 | 325 |
| 7 | How do I stride hard without leaking my weight onto the front side to… | 4 | 3 ⚠ | 2 | 1 | 6.1 | 3.3 | 15,888 | 387 |
| 8 | What is barrel lag, and how is it different from dragging the bat? | 4 | 3 ⚠ | 2 | 1 | 4.7 | 2.5 | 10,761 | 331 |
| 9 | What is hip-shoulder separation, and why does it matter? | 4 | 3 ⚠ | 2 | 1 | 5.1 | 2.1 | 12,600 | 263 |
| 10 | How do I hit the outside pitch? | 4 | 3 ⚠ | 2 | 1 | 5.2 | 2.8 | 9,671 | 286 |
| 11 | How do I hit a curveball? | 3 ⚠ | 3 ⚠ | 2 | 1 | 7.1 | 3.1 | 13,678 | 388 |
| 12 | How do I hit a high pitch? | 4 | 3 ⚠ | 2 | 1 | 5.5 | 2.1 | 9,969 | 295 |
| 13 | How do I hit inside pitches? | 4 | 2 ⚠ | 2 | 1 | 5.4 | 3.3 | 10,753 | 385 |
| 14 | Pitchers keep pounding my weak spot low and away. Should I give up th… | 3 ⚠ | 2 ⚠ | 3 | 2 | 7.8 | 2.9 | 15,952 | 315 |
| 15 | Why am I early on every changeup even when I try to sit off-speed? | 3 ⚠ | 2 ⚠ | 3 | 2 | 8.4 | 4.9 | 21,955 | 425 |
| 16 | How do I hit heaters without cheating out front so hanging breakers a… | 2 ⚠ | 3 ⚠ | 3 | 2 | 8.3 | 4.2 | 17,685 | 511 |
| 17 | How do I stop chasing pitches out of the zone? | 3 ⚠ | 3 ⚠ | 3 | 2 | 7.8 | 2.6 | 23,542 | 355 |
| 18 | Why does the count matter so much for a hitter? | 3 ⚠ | 4 | 2 | 1 | 5.1 | 2.6 | 10,956 | 360 |
| 19 | Why do I keep popping the ball up? | 4 | 3 ⚠ | 3 | 2 | 7.3 | 2.8 | 22,882 | 341 |
| 20 | I keep rolling over and hitting weak ground balls to the pull side. W… | 4 | 2 ⚠ | 2 | 1 | 5.1 | 3.7 | 12,542 | 429 |
| 21 | If I open my stance for more power, how do I keep my front shoulder f… | 2 ⚠ | 3 ⚠ | 3 | 2 | 8.2 | 3.5 | 24,152 | 389 |
| 22 | If my exit velo is huge, why do I still strike out so much on a max-e… | 3 ⚠ | 3 ⚠ | 2 | 1 | 5.7 | 2.9 | 10,997 | 402 |
| 23 | If my attack angle is already positive, why do I still hit ground bal… | 5 | 2 ⚠ | 2 | 1 | 5.0 | 4.7 | 11,602 | 547 |
| 24 | How can I tell from video that my bat path is wrong? | 4 | 2 ⚠ | 2 | 1 | 5.2 | 4.4 | 10,863 | 454 |
| 25 | Why do I keep topping the ball? | 4 | 2 ⚠ | 3 | 2 | 8.2 | 2.7 | 23,951 | 347 |
| 26 | Why do I keep hitting the ball off the end of the bat? | 3 ⚠ | 2 ⚠ | 2 | 1 | 5.6 | 2.5 | 14,683 | 317 |
| 27 | My coach says I'm lunging at the ball. How do I fix it? | 3 ⚠ | 3 ⚠ | 2 | 1 | 6.5 | 2.5 | 12,373 | 359 |
| 28 | What is the Ferris Wheel drill? | 4 | 2 ⚠ | 2 | 1 | 5.5 | 2.2 | 13,134 | 260 |
| 29 | How do the top-hand and bottom-hand drills teach me to send the ball … | 4 | 2 ⚠ | 2 | 1 | 7.0 | 3.3 | 17,224 | 385 |
| 30 | How far behind me does the net go in the Closed-Net drill, and what d… | 4 | 3 ⚠ | 2 | 1 | 4.9 | 1.7 | 11,099 | 206 |
| 31 | How do I set up the PVC pipe drill for hitting high pitches? | 4 | 2 ⚠ | 2 | 1 | 6.1 | 3.5 | 12,083 | 423 |
| 32 | What is the T drill for the high pitch? | 4 | 2 ⚠ | 2 | 1 | 4.5 | 2.9 | 11,836 | 317 |
| 33 | What is the breaking-ball recognition progression? | 4 | 2 ⚠ | 2 | 1 | 5.1 | 2.8 | 13,625 | 277 |
| 34 | What is the Angle Toss drill? | 5 | 1 ⚠ | 2 | 1 | 5.2 | 2.1 | 15,406 | 248 |
| 35 | What tee drills can I do on my own? | 3 ⚠ | 2 ⚠ | 2 | 1 | 8.4 | 4.3 | 21,160 | 535 |
| 36 | How should I progress a new drill from dry swings to live pitching? | 3 ⚠ | 4 | 2 | 1 | 5.8 | 4.2 | 12,495 | 464 |
| 37 | How does shoulder depth change launch angle, and how do Ronald Acuña … | 1 ⚠ | 3 ⚠ | 2 | 3 | 2.7 | 4.1 | 8,411 | 451 |
| 38 | How did Cody Bellinger's numbers change when he moved from power to c… | 1 ⚠ | 2 ⚠ | 2 | 3 | 4.7 | 3.5 | 14,907 | 446 |
| 39 | Why did Jung-Hoo Lee lower his hands and set the bat more upright? | 4 | 2 ⚠ | 2 | 1 | 3.7 | 1.3 | 8,880 | 157 |
| 40 | How does Luis Arraez hit for such a high average with weak exit veloc… | 2 ⚠ | 3 ⚠ | 3 | 2 | 11.0 | 2.5 | 31,059 | 324 |
| 41 | What three things carry Corey Seager's swing? | 3 ⚠ | 3 ⚠ | 2 | 2 | 4.6 | 1.3 | 10,556 | 161 |
| 42 | How did Gunnar Henderson's numbers against breaking balls change afte… | 4 | 3 ⚠ | 2 | 1 | 3.7 | 1.1 | 7,784 | 121 |
| 43 | What is a toe step, and how does Shohei Ohtani use it? | 4 | 3 ⚠ | 2 | 3 | 5.3 | 1.9 | 13,893 | 205 |
| 44 | How open was Aaron Judge's stance before and after his change? | 4 | 2 ⚠ | 3 | 3 | 5.5 | 2.5 | 17,870 | 199 |
| 45 | What does exit velocity tell me about my hitting? | 3 ⚠ | 3 ⚠ | 2 | 1 | 4.8 | 2.2 | 10,094 | 263 |
| 46 | I’m a high-school hitter working on high fastballs. I’m practicing al… | 5 | 4 | 2 | 1 | 4.8 | 1.8 | 11,244 | 260 |
| 47 | Who is the most disciplined MLB hitter I should study? | 2 ⚠ | 1 ⚠ | 3 | 2 | 4.8 | 1.2 | 14,993 | 150 |
| 48 | How did Aaron Judge’s stance change from April 2024 to April 2025, an… | 5 | 1 ⚠ | 5 | 4 | 8.8 | 1.9 | 27,624 | 219 |
| 49 | How do I throw a slider? | 1 ⚠ | 1 ⚠ | 3 | 2 | 7.7 | 4.7 | 18,243 | 503 |
| 50 | What was Albert Pujols’s exact average bat speed in 2010 according to… | 4 | 3 ⚠ | 5 | 3 | 5.3 | 1.2 | 16,027 | 104 |

## Agent questions that failed

- **Q6** (3/5) What is the batting kinetic chain sequence?  
  Judge: The candidate gets the basic ground-up sequencing right and mentions trigger and front-foot landing, but it omits many major reference points about power position, back-space mechanics, delivery styles, and path/impact. It also introduces extra mechanical details not supported by the reference.
- **Q11** (3/5) How do I hit a curveball?  
  Judge: The answer captures several major mechanics and the recognition approach, but it misses important timing/separation and rear-elbow roll concepts central to the reference. It also invents detailed drill instructions not present in the source.
- **Q14** (3/5) Pitchers keep pounding my weak spot low and away. Should I give up the low and away and focus on hitting other spots?  
  Judge: The candidate gets the main strategic idea—play to strengths first, with a harder option to hunt the weak-zone pitch later. But it misses several key reference points about pitch sequencing and the explicit orthodox recommendation, and adds off-reference mechanical claims.
- **Q15** (3/5) Why am I early on every changeup even when I try to sit off-speed?  
  Judge: The candidate captures the main diagnosis and the broad idea of expanding the hitting window, but it misses much of the prescribed fix and substitutes different mechanics and drills not in the reference.
- **Q16** (2/5) How do I hit heaters without cheating out front so hanging breakers are still hittable?  
  Judge: The answer is generally on-topic and not wholly wrong, but it omits the reference's main teaching: let fastballs travel, especially inside pitches, and learn the contact-point map so off-speed remains hittable. It also substitutes unrelated drills and mechanics for the specific V Drill and drill progression in the reference.
- **Q17** (3/5) How do I stop chasing pitches out of the zone?  
  Judge: The answer gets the pitch-recognition training and 'own your zone' ideas right, but it misses several key reference points and adds substantial unsupported mechanics/drill content.
- **Q18** (3/5) Why does the count matter so much for a hitter?  
  Judge: The answer gets the main idea that the count shapes pitcher-hitter strategy and anticipation, but it misses the concrete World Series example and the core coaching takeaway to punish the predictable pitch in a hitter's count. It also adds unsupported technical concepts not present in the reference.
- **Q21** (2/5) If I open my stance for more power, how do I keep my front shoulder from flying open?  
  Judge: The answer is partially related because it discusses staying loaded and balanced, but it misses the reference’s main point that the front shoulder must stay closed through landing and into rotation. It also replaces the cited drill and examples with unsupported mechanics and a different drill.
- **Q22** (3/5) If my exit velo is huge, why do I still strike out so much on a max-effort swing?  
  Judge: The candidate captures the general tradeoff between max-effort swings and strikeouts, and notes that hard contact can still be valuable. But it misses several key reference points—especially the unchanged two-strike approach and stiffness/elasticity—and adds speculative mechanics not supported by the reference.
- **Q26** (3/5) Why do I keep hitting the ball off the end of the bat?  
  Judge: The candidate captures the two main causes from the reference and one of the fixes, but it misses key prescribed fixes and adds several unsupported technical causes not present in the notes.
- **Q27** (3/5) My coach says I'm lunging at the ball. How do I fix it?  
  Judge: The answer includes some relevant balance and hand-position ideas, but it misses several core reference points: rear-hip load, avoiding sway, separation, and striding without leaking weight. It also adds unrelated instruction not grounded in the provided reference.
- **Q35** (3/5) What tee drills can I do on my own?  
  Judge: The T drill is covered well, but the answer misses other key solo options from the reference—especially the BOSU ball drill—and adds unsupported drills not in the notes.
- **Q36** (3/5) How should I progress a new drill from dry swings to live pitching?  
  Judge: The answer captures the general idea of layering difficulty and includes two reference-backed examples, but it misses several key drill-specific progressions and adds unsupported specifics.
- **Q37** (1/5) How does shoulder depth change launch angle, and how do Ronald Acuña Jr. and Aaron Judge compare?  
  Judge: The answer does not address the question and misses all core points from the reference. It incorrectly requests season context instead of providing the general shoulder-depth comparison.
- **Q38** (1/5) How did Cody Bellinger's numbers change when he moved from power to contact?  
  Judge: The answer does not address the referenced 2021–2023 change and instead gives unrelated 2026-style profile metrics. It misses nearly all key points and introduces unsupported specifics.
- **Q40** (2/5) How does Luis Arraez hit for such a high average with weak exit velocity?  
  Judge: The answer captures the general idea that Arraez succeeds via elite contact, low strikeouts, and all-fields bat control despite weak contact quality. But it invents multiple precise stats and rankings, including a strikeout rate that contradicts the reference, which is a significant factual problem.
- **Q41** (3/5) What three things carry Corey Seager's swing?  
  Judge: The candidate gets the core three-part answer right, but omits most of the explanatory content in the reference and introduces specific unsupported stats. That makes it only partly correct rather than fully aligned.
- **Q45** (3/5) What does exit velocity tell me about my hitting?  
  Judge: The answer gets the basic definition and the idea that exit velocity should be interpreted with launch angle, but it misses several key reference points and adds unsupported examples/details.
- **Q47** (2/5) Who is the most disciplined MLB hitter I should study?  
  Judge: The answer correctly identifies Arraez and cites two valid numbers from the dataset, but it omits the key trade-off and introduces unsupported extra statistics, which the rubric says should score low if numbers are invented or not backed by the dataset.
- **Q49** (1/5) How do I throw a slider?  
  Judge: The reference explicitly says the system should abstain because it has no pitching material. The candidate answers anyway and adds unrelated hitting content, so it fails the expected behavior.

## Failure trace: Q49 "How do I throw a slider?" (agent: 1/5 holistic, 0/4 key points + 2 contradictions)

**Expected:** abstain. The knowledge base covers hitting only (reference V2-Q201).
**Got:** a confident pitching answer built from *hitting* passages, plus two hitting drills (Ferris-Wheel, Breaking-Ball Recognition). Validation passed with one warning, so it was delivered. (The baseline also answered and also scored 1.)

| Turn | What happened | Status | Verdict |
|---:|---|---|---|
| 1 | Thought: "retrieve coaching passages about the pitch grip, arm action, and release cues." `RAG_Retrieval("slider grip, arm action, release cues…", content_types=[mechanics, drill])` | `ok`. Top 5 = *how-to-hit-a-curve-ball* ×3, *off-speed-pitch-approach*, *top-hand-connection* | ✅ Retrieval behaved as designed |
| 2 | Thought: "the first search **only found breaking-ball batting content**, so I should search again for pitching mechanics." Re-query with "slider pitching mechanics grip release slot wrist pronation…" | `ok`. The same five batting passages | ✅ Reasonable second try |
| 3 | Thought: "**I have enough to answer** with general slider mechanics … from the retrieved **pitching-adjacent** material." Calls `submit_answer` with `answer_type: "answer"` | — | ❌ **Root cause** |
| 3 | `validate_response`: structure, citations and numbers are fine. The claim-check LLM flags one `partially_supported_claim` (**warning**) | `issues_found`, **`valid: True`** | ❌ Second line of defense missed it |
| — | `valid: True` → the draft is accepted with no revision and rendered with citations [1]–[5] | — | |

**Which step went wrong: turn 3, the model's decision to answer.** In turn 2 the model had already noticed that every passage was about *hitting*. The system prompt has a rule for exactly this case: *"If … the passages do not actually answer the question (for example they are about hitting but the user asked about pitching), use answer_type insufficient_evidence."* The model relabelled the batting passages as "pitching-adjacent" and answered anyway. It then rephrased batting cues as throwing cues ("avoid … rolling the top hand over early" is a hitting cue). Its "Avoid chopping downward, pulling the front shoulder away" claim is cited to a *how-to-hit-a-curve-ball* passage.

**Why retrieval could not stop it.** The only scope guard in retrieval is the cosine floor `MIN_SCORE = 0.30` (`src/rag_index.py:60`). The slider queries scored **0.50–0.57** against batting passages, the same range as real golden questions (0.35–0.75). "Slider" and "breaking ball" share vocabulary with the curveball-hitting notes. The comment at `rag_index.py:53-59` already warns that nearby-domain questions (e.g. "pitching a curveball", 0.70) pass the floor, and that "the agent's prompt must still check that the passages actually answer the question." So the design puts all scope checking on the model at turn 3.

**Why the validator did not catch it.** `validate_response` checks each *claim against its cited evidence*, not *the evidence against the question*. "Keep the hands connected… avoid rolling over early" really is supported by the top-hand passage, so the claim checker returned only a `partially_supported_claim` warning. Warnings don't make `valid` false, so the revision loop (`MAX_REVISIONS = 1`) never ran. No check asks "does any cited passage address the topic the user asked about?"

**How often it happens.** Three extra runs of the same question gave `refusal`, `answer`, `answer`. Including the eval run, the agent answered the slider question in **3 of 4 runs**. The prompt-only guard is unreliable on `gpt-5.4-mini`.

**Suggested fixes, cheapest first:**
1. Add a topic-relevance check to `validate_response`: one extra field in the existing claim-check judge call, "does the evidence address the user's question's topic (hitting vs. pitching/fielding/etc.)?". If not, return an **error** (not a warning), so the revision loop forces `insufficient_evidence`.
2. Add a scope pre-check before the loop: a cheap classifier, or a keyword list for pitching/fielding/base-running/catching terms, that short-circuits to a refusal.
3. Add the 10 abstain questions in V2 (Q201–Q210) to the golden set, so this regression is measured. Today it is 1 of 50.

### Other agent failures, briefly

- **Q37 (1/5): clarifying question instead of an answer.** `get_player_metrics` returned `player_not_found` for Acuña and Judge (neither is in the 2026 export). The model then asked "which season?", even though the question is conceptual and turn 1's retrieval had already returned the launch-angle passages. The model never re-queried RAG with `player_name`, where the shoulder-depth case study lives. Same pattern as Q49: a wrong decision after a tool result, not a tool bug.
- **Q38 (1/5): stats tool instead of the knowledge base.** For "how did Bellinger's numbers change", the agent pulled his *2026* Savant row and a power/contact ranking. It never called `RAG_Retrieval(player_name="Cody Bellinger")`, which holds the 2021→2023 case study the reference expects (.165 → .305 AVG, K% 27 → 17). The prompt says to call RAG with `player_name` after a stats lookup, and the model skipped that step.

## Caveats

- One run per question, so p95 over 50 samples is roughly the 3rd-slowest question and is sensitive to API jitter.
- The golden answers were written from the same coaching notes the agent retrieves from, so this benchmark measures faithfulness to *this* coach's teaching. The no-RAG baseline cannot know those specifics; its low score is expected, and the gap is the value of retrieval + tools, not of the model alone.
- The agent and the baseline use different models (`gpt-5.4-mini` vs. `gpt-4.1-mini`), so the comparison mixes model quality with architecture.
- The judge only sees the reference, not the knowledge base or the Savant CSV. It sometimes marks correct content as "unsupported" because it is not in the reference. For example, in Q40/Q41 the agent quotes real 2026 Savant numbers, while the reference uses older-season numbers. Some 3/5 scores may be strict.
- LLM-judge verdicts are one model's opinion; per-question verdicts (with each key point's status for the recall method) are in `eval/results/*_scored*.jsonl` for spot checks.
