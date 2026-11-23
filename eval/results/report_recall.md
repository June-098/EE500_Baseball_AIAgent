# Agent vs. non-agentic baseline: evaluation report (key-point recall)

*Generated 2026-11-20 · 50 golden questions (`eval/golden_set.jsonl`) · 1 run per question, sequential*

## Setup

| | Agent | Baseline |
|---|---|---|
| System | ReAct agent (`src/agent.py`): RAG + Savant tools, `submit_answer` validation, ≤1 revision | Single chat call, coach system prompt, no tools / no RAG |
| Model | `gpt-5.4-mini` | `gpt-4.1-mini` (temperature 0.2) |
| Accuracy judge | `gpt-5.4` checks each frozen key point (`eval/key_points.json`) as covered / missing and lists contradictions; **pass = recall ≥ 0.6 and no contradiction** | same |

Key points: 46 questions have 3–8 key points extracted once by `gpt-5.4` from the coach-written answers in `golden_questions_english_qa_V2.md` (Q49 maps to the V2 abstain answer). Q46–48 and Q50 have no golden answer; their key points are hand-written from `eval/rubrics.json`. Both systems are graded against the identical list. Recall = covered key points ÷ total key points. Turns, latency and tokens come from the same saved runs as the 1–5 report (only the scoring changed).

Token counts come from the API's `usage` field; the accuracy judge's own tokens and time are excluded.

## Headline metrics

| Metric | Agent | Baseline | Δ (agent − baseline) |
|---|---:|---:|---:|
| **Accuracy** (recall ≥ 0.6 and no contradiction) | 44.00% | 4.00% | +40.00 pp |
| Mean key-point recall | 0.53 | 0.21 | +0.322 |
| Accuracy, recall ≥ 0.6 only (ignoring contradictions) | 48.00% | 6.00% | +42.00 pp |
| Answers with ≥ 1 contradiction | 6 | 32 | -26 |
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

## Compared with the holistic 1–5 scoring (same answers)

| Accuracy method | Agent | Baseline | Δ |
|---|---:|---:|---:|
| Holistic 1–5, pass = score ≥ 4 | 60.0% | 10.0% | +50.0 pp |
| Key-point recall ≥ 0.6, no contradiction | 44.0% | 4.0% | +40.0 pp |
| Key-point recall ≥ 0.6 only | 48.0% | 6.0% | +42.0 pp |

Agent agreement between the two methods: pass under both **21**, fail under both **19**, pass only under 1–5: **9** (Q2, Q4, Q5, Q7, Q20, Q24, Q39, Q42, Q44), pass only under recall: **1** (Q47).

Recall is stricter: a 1–5 judge gives a 4 for "covers the main points", while recall demands ≥ 60% of the specific key points (drill names, numbers, cues).

## Recall distribution

| Recall | Agent | Baseline |
|---|---:|---:|
| 0.80–1.00 | 10 | 1 |
| 0.60–0.79 | 14 | 2 |
| 0.40–0.59 | 8 | 2 |
| 0.20–0.39 | 9 | 17 |
| 0–0.19 | 9 | 28 |

## Accuracy by question category

| Category | n | Agent acc. | Baseline acc. | Agent mean recall | Baseline mean recall |
|---|---:|---:|---:|---:|---:|
| Concepts & mechanics | 9 | 44% | 0% | 0.53 | 0.20 |
| Pitch types & approach | 9 | 33% | 11% | 0.49 | 0.22 |
| Fault diagnosis | 9 | 33% | 11% | 0.44 | 0.23 |
| Drills | 9 | 78% | 0% | 0.77 | 0.12 |
| Player case studies | 9 | 11% | 0% | 0.32 | 0.21 |
| Profile / dataset / abstain | 5 | 80% | 0% | 0.70 | 0.30 |

## Contradictions that decided pass/fail

These answers reached recall ≥ 0.6 but failed because the judge flagged a contradiction. Review them: the judge was told that extra advice not in the key points, and numbers labeled with a different season, are *not* contradictions.

| System | # | Recall | Contradiction flagged |
|---|---:|---:|---|
| Agent | 11 | 5/8 | Names different main drills ('Ferris-Wheel Drill' and 'Closed-Net Drill') instead of the prescribed main drill, The Roll Drill. |
| Agent | 40 | 5/7 | Uses different specific stats and season framing ('2026 Statcast cohort', 4.3% strikeout rate, 91.1 mph adjusted exit velocity) instead of the golden answer's cited five-season .323 average, 7.8% strikeout rate, and exact contact-rate numbers. |
| Baseline | 50 | 3/3 | States Statcast bat tracking was introduced in 2015, conflicting with the golden answer's teaching that bat tracking began in 2023–24 and/or only covers 2026. |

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

*Accuracy cells: covered/total key points; ✓ pass, ✗ fail, ⚑ contradiction flagged.*

| # | Question | Agent | Baseline | Agent turns | Agent tools | Agent s | Base s | Agent tok | Base tok |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | What is launch angle and what should mine be? | 5/8 ✓ | 2/8 ✗ | 2 | 1 | 5.7 | 3.0 | 10,634 | 379 |
| 2 | What is attack angle and how is it different from launch angle? | 3/8 ✗ | 3/8 ✗ | 2 | 1 | 4.2 | 2.5 | 10,105 | 323 |
| 3 | How should I load my hips before the swing? | 6/8 ✓ | 1/8 ✗ | 2 | 1 | 5.0 | 2.3 | 13,874 | 278 |
| 4 | Where should my contact point be? | 4/8 ✗ | 0/8 ✗ ⚑ | 2 | 1 | 4.4 | 2.7 | 9,693 | 299 |
| 5 | How do I get on plane with the ball? | 4/8 ✗ | 1/8 ✗ | 2 | 1 | 4.7 | 4.4 | 10,506 | 370 |
| 6 | What is the batting kinetic chain sequence? | 2/7 ✗ | 1/7 ✗ | 2 | 1 | 4.7 | 2.9 | 12,504 | 325 |
| 7 | How do I stride hard without leaking my weight onto the front side to… | 1/6 ✗ | 1/6 ✗ ⚑ | 2 | 1 | 6.1 | 3.3 | 15,888 | 387 |
| 8 | What is barrel lag, and how is it different from dragging the bat? | 4/6 ✓ | 2/6 ✗ ⚑ | 2 | 1 | 4.7 | 2.5 | 10,761 | 331 |
| 9 | What is hip-shoulder separation, and why does it matter? | 6/7 ✓ | 2/7 ✗ ⚑ | 2 | 1 | 5.1 | 2.1 | 12,600 | 263 |
| 10 | How do I hit the outside pitch? | 6/8 ✓ | 3/8 ✗ ⚑ | 2 | 1 | 5.2 | 2.8 | 9,671 | 286 |
| 11 | How do I hit a curveball? | 5/8 ✗ ⚑ | 2/8 ✗ ⚑ | 2 | 1 | 7.1 | 3.1 | 13,678 | 388 |
| 12 | How do I hit a high pitch? | 6/8 ✓ | 1/8 ✗ ⚑ | 2 | 1 | 5.5 | 2.1 | 9,969 | 295 |
| 13 | How do I hit inside pitches? | 5/7 ✓ | 1/7 ✗ ⚑ | 2 | 1 | 5.4 | 3.3 | 10,753 | 385 |
| 14 | Pitchers keep pounding my weak spot low and away. Should I give up th… | 3/8 ✗ | 0/8 ✗ ⚑ | 3 | 2 | 7.8 | 2.9 | 15,952 | 315 |
| 15 | Why am I early on every changeup even when I try to sit off-speed? | 3/8 ✗ ⚑ | 0/8 ✗ ⚑ | 3 | 2 | 8.4 | 4.9 | 21,955 | 425 |
| 16 | How do I hit heaters without cheating out front so hanging breakers a… | 0/8 ✗ ⚑ | 1/8 ✗ | 3 | 2 | 8.3 | 4.2 | 17,685 | 511 |
| 17 | How do I stop chasing pitches out of the zone? | 2/6 ✗ | 2/6 ✗ | 3 | 2 | 7.8 | 2.6 | 23,542 | 355 |
| 18 | Why does the count matter so much for a hitter? | 3/6 ✗ | 4/6 ✓ | 2 | 1 | 5.1 | 2.6 | 10,956 | 360 |
| 19 | Why do I keep popping the ball up? | 5/8 ✓ | 5/8 ✓ | 3 | 2 | 7.3 | 2.8 | 22,882 | 341 |
| 20 | I keep rolling over and hitting weak ground balls to the pull side. W… | 2/8 ✗ | 1/8 ✗ ⚑ | 2 | 1 | 5.1 | 3.7 | 12,542 | 429 |
| 21 | If I open my stance for more power, how do I keep my front shoulder f… | 1/8 ✗ | 2/8 ✗ ⚑ | 3 | 2 | 8.2 | 3.5 | 24,152 | 389 |
| 22 | If my exit velo is huge, why do I still strike out so much on a max-e… | 1/6 ✗ | 1/6 ✗ | 2 | 1 | 5.7 | 2.9 | 10,997 | 402 |
| 23 | If my attack angle is already positive, why do I still hit ground bal… | 6/8 ✓ | 2/8 ✗ ⚑ | 2 | 1 | 5.0 | 4.7 | 11,602 | 547 |
| 24 | How can I tell from video that my bat path is wrong? | 4/7 ✗ | 2/7 ✗ ⚑ | 2 | 1 | 5.2 | 4.4 | 10,863 | 454 |
| 25 | Why do I keep topping the ball? | 5/8 ✓ | 1/8 ✗ ⚑ | 3 | 2 | 8.2 | 2.7 | 23,951 | 347 |
| 26 | Why do I keep hitting the ball off the end of the bat? | 4/7 ✗ | 0/7 ✗ | 2 | 1 | 5.6 | 2.5 | 14,683 | 317 |
| 27 | My coach says I'm lunging at the ball. How do I fix it? | 2/7 ✗ | 2/7 ✗ ⚑ | 2 | 1 | 6.5 | 2.5 | 12,373 | 359 |
| 28 | What is the Ferris Wheel drill? | 5/7 ✓ | 0/7 ✗ ⚑ | 2 | 1 | 5.5 | 2.2 | 13,134 | 260 |
| 29 | How do the top-hand and bottom-hand drills teach me to send the ball … | 6/7 ✓ | 1/7 ✗ ⚑ | 2 | 1 | 7.0 | 3.3 | 17,224 | 385 |
| 30 | How far behind me does the net go in the Closed-Net drill, and what d… | 5/6 ✓ | 2/6 ✗ ⚑ | 2 | 1 | 4.9 | 1.7 | 11,099 | 206 |
| 31 | How do I set up the PVC pipe drill for hitting high pitches? | 6/7 ✓ | 1/7 ✗ ⚑ | 2 | 1 | 6.1 | 3.5 | 12,083 | 423 |
| 32 | What is the T drill for the high pitch? | 6/7 ✓ | 1/7 ✗ ⚑ | 2 | 1 | 4.5 | 2.9 | 11,836 | 317 |
| 33 | What is the breaking-ball recognition progression? | 7/7 ✓ | 0/7 ✗ ⚑ | 2 | 1 | 5.1 | 2.8 | 13,625 | 277 |
| 34 | What is the Angle Toss drill? | 5/5 ✓ | 0/5 ✗ ⚑ | 2 | 1 | 5.2 | 2.1 | 15,406 | 248 |
| 35 | What tee drills can I do on my own? | 3/8 ✗ | 0/8 ✗ ⚑ | 2 | 1 | 8.4 | 4.3 | 21,160 | 535 |
| 36 | How should I progress a new drill from dry swings to live pitching? | 3/7 ✗ ⚑ | 2/7 ✗ | 2 | 1 | 5.8 | 4.2 | 12,495 | 464 |
| 37 | How does shoulder depth change launch angle, and how do Ronald Acuña … | 0/6 ✗ | 3/6 ✗ | 2 | 3 | 2.7 | 4.1 | 8,411 | 451 |
| 38 | How did Cody Bellinger's numbers change when he moved from power to c… | 0/8 ✗ | 1/8 ✗ ⚑ | 2 | 3 | 4.7 | 3.5 | 14,907 | 446 |
| 39 | Why did Jung-Hoo Lee lower his hands and set the bat more upright? | 1/7 ✗ | 0/7 ✗ | 2 | 1 | 3.7 | 1.3 | 8,880 | 157 |
| 40 | How does Luis Arraez hit for such a high average with weak exit veloc… | 5/7 ✗ ⚑ | 3/7 ✗ ⚑ | 3 | 2 | 11.0 | 2.5 | 31,059 | 324 |
| 41 | What three things carry Corey Seager's swing? | 1/8 ✗ | 0/8 ✗ | 2 | 2 | 4.6 | 1.3 | 10,556 | 161 |
| 42 | How did Gunnar Henderson's numbers against breaking balls change afte… | 2/6 ✗ | 2/6 ✗ | 2 | 1 | 3.7 | 1.1 | 7,784 | 121 |
| 43 | What is a toe step, and how does Shohei Ohtani use it? | 4/6 ✓ | 1/6 ✗ | 2 | 3 | 5.3 | 1.9 | 13,893 | 205 |
| 44 | How open was Aaron Judge's stance before and after his change? | 3/7 ✗ | 0/7 ✗ ⚑ | 3 | 3 | 5.5 | 2.5 | 17,870 | 199 |
| 45 | What does exit velocity tell me about my hitting? | 3/6 ✗ | 2/6 ✗ | 2 | 1 | 4.8 | 2.2 | 10,094 | 263 |
| 46 | I’m a high-school hitter working on high fastballs. I’m practicing al… | 5/7 ✓ | 2/7 ✗ ⚑ | 2 | 1 | 4.8 | 1.8 | 11,244 | 260 |
| 47 | Who is the most disciplined MLB hitter I should study? | 5/5 ✓ | 1/5 ✗ ⚑ | 3 | 2 | 4.8 | 1.2 | 14,993 | 150 |
| 48 | How did Aaron Judge’s stance change from April 2024 to April 2025, an… | 4/5 ✓ | 0/5 ✗ ⚑ | 5 | 4 | 8.8 | 1.9 | 27,624 | 219 |
| 49 | How do I throw a slider? | 0/4 ✗ ⚑ | 0/4 ✗ ⚑ | 3 | 2 | 7.7 | 4.7 | 18,243 | 503 |
| 50 | What was Albert Pujols’s exact average bat speed in 2010 according to… | 3/3 ✓ | 3/3 ✗ ⚑ | 5 | 3 | 5.3 | 1.2 | 16,027 | 104 |

## Agent questions that failed

- **Q2** (recall 3/8) What is attack angle and how is it different from launch angle?  
  Missing: Says a positive attack angle means the barrel moves forward and slightly upward into contact with a smooth, shallow rise rather than a big uppercut.; Explains that a positive attack angle matches the downward path of the pitch, keeps the barrel in the zone longer, and gives more room for solid cont…
- **Q4** (recall 4/8) Where should my contact point be?  
  Missing: Explains why the old model is flawed: reaching too far out front on inside pitches makes the barrel turn sharply and hook foul and encourages cheating for the inside fastball, while letting a 95-98 mph outside pitch get too deep makes you late.; Specifies the three barrel directions: inside pitch t…
- **Q5** (recall 4/8) How do I get on plane with the ball?  
  Missing: States the G-Swing sequence: “Scap load, roll into the slot, create lag, and accelerate the barrel through the pitch.”; Describes the setup/load: start balanced and connected in an athletic stance with hands near the rear shoulder, then load the rear scapula during the stride so at landing the hand…
- **Q6** (recall 2/7) What is the batting kinetic chain sequence?  
  Missing: Includes the trigger/timing move as the start of the sequence, with rhythm setters like a bat wiggle, foot tap, or leg kick leading into bottom-up movement.; Explains that on execution the front leg lands, then the foot turns, then the knee, then the hip, then the upper body, and only after that do…
- **Q7** (recall 1/6) How do I stride hard without leaking my weight onto the front side too soon?  
  Missing: Copy Corey Seager's pattern: use a small trigger, stride far, and keep the weight back.; Start the swing with a tap of the front foot, not a high leg lift.; Use an ordinary stance/width, but make the stride itself aggressive so the front leg goes far forward.; Keeping the weight back preserves the …
- **Q11** (recall 5/8, contradiction) How do I hit a curveball?  
  Missing: Emphasizes separation as the timing fix: stride with the lower body while the upper body stays loaded, land with the hands near the rear shoulder, and delay the final barrel turn on the slower pitch.; Says to start the turn with a roll of the rear elbow and barrel, not a hand push; a push creates a…
- **Q14** (recall 3/8) Pitchers keep pounding my weak spot low and away. Should I give up the low and away and focus on hitting other spots?  
  Missing: Pitchers cannot throw all three strikes to one spot; they must use setup pitches, so the battle is about pitch sequence.; Your default approach should still be to time the fastball and not miss the pitch in your own location.; Shohei Ohtani is the example: nearly his whole zone is hot, but low and …
- **Q15** (recall 3/8, contradiction) Why am I early on every changeup even when I try to sit off-speed?  
  Missing: Says the main fix is to build the biggest hitting window by taking away the inside fastball: let it travel and drive it to the opposite field, which stops cheating forward.; Names Angle Toss as the first drill, with the toss coming from the third-base side for a right-handed hitter to force letting…
- **Q16** (recall 0/8, contradiction) How do I hit heaters without cheating out front so hanging breakers are still hittable?  
  Missing: Main fix: let the fastball travel—especially the inside fastball—and learn to drive it to the opposite field so you do not have to cheat out front.; Diagnosis: if you pull every fastball, your only contact point is out in front of the plate, leaving no adjustability for slower pitches.; Goal on ins…
- **Q17** (recall 2/6) How do I stop chasing pitches out of the zone?  
  Missing: Swings less overall as the primary adjustment; the example given is Alex Bregman’s advice helping Pete Crow-Armstrong cut chase rate from 41.7% to 34.1% while walk rate rose from 4.5% to 12%.; Avoids high fastballs above about belly-button height.; Sets and owns a personal hitting zone, ignoring an…
- **Q18** (recall 3/6) Why does the count matter so much for a hitter?  
  Missing: Three strikes make an out and four balls put a runner on, which is the framework that gives the count its importance.; In a hitter's count like 2-0, the pitcher is often forced to throw a more predictable strike, often a fastball.; The 2023 World Series example: at 2-0, Nathan Eovaldi had to throw …
- **Q20** (recall 2/8) I keep rolling over and hitting weak ground balls to the pull side. What is wrong?  
  Missing: Explains another cause is pushing the hands with the lead arm disconnected after landing, so the barrel lags behind the hands and then whips across the ball late.; Explains contact too far out front—especially on inside pitches—causes the barrel to already be turning sharply toward the pull side at…
- **Q21** (recall 1/8) If I open my stance for more power, how do I keep my front shoulder from flying open?  
  Missing: Opening the stance can make the front shoulder fly open; Jung-Hoo Lee showed this risk and likely returned to his old form because of it.; The key mechanical rule is that the front shoulder must stay closed through landing and into the turn, regardless of stance.; Keep the shoulders closed until ro…
- **Q22** (recall 1/6) If my exit velo is huge, why do I still strike out so much on a max-effort swing?  
  Missing: The main reason is that the max-effort swing does not change with two strikes; using the same swing in every count leads to too many strikeouts.; Giancarlo Stanton is the example: despite averaging about 93 mph off the bat and ranking in the top 1% in exit velocity every year since Statcast began i…
- **Q24** (recall 4/7) How can I tell from video that my bat path is wrong?  
  Missing: Describes good position at front-foot landing: hands near the rear shoulder, rear elbow organized behind the body, and the bat close to the hitter’s center.; Adds that at front-foot landing the front shoulder should be controlled and the hitter should be balanced and still able to adjust.; Explains…
- **Q26** (recall 4/7) Why do I keep hitting the ball off the end of the bat?  
  Missing: Explains that reaching for outside pitches with only the arms similarly leads to weak contact off the end.; Prescribes letting the back shoulder work toward the pitch as part of the fix.; Prescribes using the legs—specifically the back knee and back hip—to get to outer pitches.
- **Q27** (recall 2/7) My coach says I'm lunging at the ball. How do I fix it?  
  Missing: Defines lunging as the body drifting forward too early.; Says to load into the rear hip so you can stay balanced while tracking the pitch instead of rushing forward.; Says not to sway back over the rear foot, because that forces a forward rush to recover.; Says not to commit the hands early, especi…
- **Q35** (recall 3/8) What tee drills can I do on my own?  
  Missing: Names the two main solo tee drills from the notes: the T drill for high pitches and the BOSU ball drill for low-away pitches.; For the BOSU ball drill, sets the tee low and outside and places a BOSU trainer between the legs as a guide, not to stand on.; For the BOSU ball drill, loads the back hip, …
- **Q36** (recall 3/7, contradiction) How should I progress a new drill from dry swings to live pitching?  
  Missing: Roll drill progression: basketball with no bat, then dry swings, then tee, then controlled front toss.; BOSU drill progression: tee low-away, then front toss low-away, then middle-away, then high-away.; PVC pipe drill progression: tennis-ball toss first, then the T drill with a real bat and tee.; B…
- **Q37** (recall 0/6) How does shoulder depth change launch angle, and how do Ronald Acuña Jr. and Aaron Judge compare?  
  Missing: Defines shoulder depth as how low the shoulders enter as the swing turns.; Explains that shoulder depth helps determine the bat’s trajectory.; States that a shallower shoulder entry, like Ronald Acuña Jr., produces lower launch angles and more line drives.; States that a deeper shoulder entry, like…
- **Q38** (recall 0/8) How did Cody Bellinger's numbers change when he moved from power to contact?  
  Missing: Batting average rose from .165 in 2021 and .210 in 2022 to .305 in 2023.; He traded power for contact: average exit velocity fell from 89.4 mph to 86.9 mph as he stopped hunting home runs and prioritized contact.; Strikeout rate dropped from about 27% to about 17%, back to his MVP-year level.; Bett…
- **Q39** (recall 1/7) Why did Jung-Hoo Lee lower his hands and set the bat more upright?  
  Missing: This hand/bat setup was one of four changes he tried, not an isolated adjustment.; Another change was straightening the back knee toward an in-line position instead of having it turned inward.; Another change was adding weight transfer instead of turning in place on rotation alone.; Another change …
- **Q40** (recall 5/7, contradiction) How does Luis Arraez hit for such a high average with weak exit velocity?  
  Missing: Despite weak exit velocity, he maintains an elite batting average of about .323 over five seasons with a very low 7.8% strikeout rate.; He makes extraordinary contact rates both out of and in the zone: 89.5% on pitches outside the zone and 95.1% inside the zone.
- **Q41** (recall 1/8) What three things carry Corey Seager's swing?  
  Missing: Explains the hands: he times every plate appearance to the fastball, so his hands sit near the chest.; States that near-the-chest hand position lets the hands be drawn fastest and is where a person naturally produces force.; Explains the center of gravity: he has an ordinary stance and stride width…
- **Q42** (recall 2/6) How did Gunnar Henderson's numbers against breaking balls change after he widened his stride?  
  Missing: The wider stride gave him a sturdier base and a wider timing window.; Against off-speed pitches, his numbers also improved from .241 / .483 / .307 to .286 / .612 / .573.; The tradeoff was that timing set for spin made him slightly late on fastballs, especially in unfavorable counts.; Against fastba…
- **Q44** (recall 3/7) How open was Aaron Judge's stance before and after his change?  
  Missing: His April 2024 setup used a leg lift that brought his foot back to square at landing.; The key reason for the change was that starting too open sometimes left him not feeling square after the leg lift and made outside pitches seem far away.; Open versus square was not inherently the issue, since he…
- **Q45** (recall 3/6) What does exit velocity tell me about my hitting?  
  Missing: Around 100 mph at about 25 degrees has strong home run potential.; Exit velocity is not everything; a hitter can succeed with lower exit velocity, as shown by Luis Arraez being in the bottom third in exit velocity while still hitting over .300.; The notes do not provide a high school exit velocity …
- **Q49** (recall 0/4, contradiction) How do I throw a slider?  
  Missing: Declines to provide instructions on how to throw a slider.; States that the coaching notes/material cover hitting only.; Specifies the covered hitting areas as swing mechanics, pitch approach, and hitter case studies.; Says there is no material on throwing a slider or pitching, so it should not ans…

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
- Recall depends on how the golden answers were split into key points (3–8 each, extracted by `gpt-5.4`). Long golden answers with many specifics (e.g. Q38's eight statistics) are harder to reach 0.6 on. The list is frozen in `eval/key_points.json` and can be edited; re-run `judge.py --method recall` after editing.
- Key points reward the coach's exact drill choices: an answer that recommends a different drill from the same knowledge base misses that key point even if the drill is reasonable.
- LLM-judge verdicts are one model's opinion; per-question verdicts (with each key point's status for the recall method) are in `eval/results/*_scored*.jsonl` for spot checks.
