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
