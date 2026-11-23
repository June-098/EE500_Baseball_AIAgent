#!/usr/bin/env python3
"""Build the agent vs. non-agentic baseline report, side by side.

    python eval/report.py                  # holistic 1-5 scoring  -> results/report.md
    python eval/report.py --method recall  # key-point recall      -> results/report_recall.md

Needs <system>_scored.jsonl (score) or <system>_scored_recall.jsonl (recall) for
agent and baseline. If eval/results/failure_analysis.md exists, it is appended
as the failure trace.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date

import numpy as np

from common import PASS_SCORE, RECALL_PASS, RESULTS_DIR, read_jsonl, summarize

CATEGORIES = [  # golden_set.jsonl is ordered by topic
    ("Concepts & mechanics", range(1, 10)),
    ("Pitch types & approach", range(10, 19)),
    ("Fault diagnosis", range(19, 28)),
    ("Drills", range(28, 37)),
    ("Player case studies", range(37, 46)),
    ("Profile / dataset / abstain", range(46, 51)),
]


def fmt(v, unit=""):
    return "n/a" if v is None else f"{v:,}{unit}" if isinstance(v, int) else f"{v:,.2f}{unit}"


def cut(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def passed(r: dict, method: str) -> bool:
    return r["judge"]["passed"] if method == "recall" else r["judge"]["score"] >= PASS_SCORE


def value(r: dict, method: str) -> float:
    return r["judge"]["recall"] if method == "recall" else r["judge"]["score"]


def cell(r: dict, method: str) -> str:
    j = r["judge"]
    if method == "recall":
        mark = "✓" if j["passed"] else "✗"
        return f"{j['covered']}/{j['total']} {mark}" + (" ⚑" if j["contradictions"] else "")
    return f"{j['score']}" + ("" if j["score"] >= PASS_SCORE else " ⚠")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=["score", "recall"], default="score")
    args = parser.parse_args()
    m = args.method
    suffix = "_recall" if m == "recall" else ""

    agent = read_jsonl(RESULTS_DIR / f"agent_scored{suffix}.jsonl")
    base = read_jsonl(RESULTS_DIR / f"baseline_scored{suffix}.jsonl")
    a, b = summarize(agent), summarize(base)
    a_model = agent[0].get("model", "agent")
    b_model = base[0].get("model", "baseline")
    judge = agent[0]["judge"]["model"]

    if m == "recall":
        method_desc = (f"`{judge}` checks each frozen key point (`eval/key_points.json`) as covered / missing and "
                       f"lists contradictions; **pass = recall ≥ {RECALL_PASS} and no contradiction**")
        title = "Agent vs. non-agentic baseline: evaluation report (key-point recall)"
    else:
        method_desc = f"`{judge}`, 1–5 score vs. golden reference; pass = score ≥ {PASS_SCORE}"
        title = "Agent vs. non-agentic baseline: evaluation report"

    L: list[str] = []
    L += [f"# {title}", "",
          f"*Generated {date.today().isoformat()} · {a['n']} golden questions (`eval/golden_set.jsonl`) · "
          f"1 run per question, sequential*", "",
          "## Setup", "",
          "| | Agent | Baseline |", "|---|---|---|",
          f"| System | ReAct agent (`src/agent.py`): RAG + Savant tools, `submit_answer` validation, ≤1 revision | "
          f"Single chat call, coach system prompt, no tools / no RAG |",
          f"| Model | `{a_model}` | `{b_model}` (temperature 0.2) |",
          f"| Accuracy judge | {method_desc} | same |", ""]
    if m == "recall":
        L += ["Key points: 46 questions have 3–8 key points extracted once by `gpt-5.4` from the coach-written answers "
              "in `golden_questions_english_qa_V2.md` (Q49 maps to the V2 abstain answer). Q46–48 and Q50 have no golden "
              "answer; their key points are hand-written from `eval/rubrics.json`. Both systems are graded against the "
              "identical list. Recall = covered key points ÷ total key points. Turns, latency and tokens come from the "
              "same saved runs as the 1–5 report (only the scoring changed).", ""]
    else:
        L += ["References: 46 questions use the coach-written answers in `golden_questions_english_qa_V2.md`; "
              "Q46–48 and Q50 use expected-behavior rubrics in `eval/rubrics.json` "
              "(Q49 maps to the V2 abstain answer).", ""]
    L += ["Token counts come from the API's `usage` field; the accuracy judge's own tokens and time are excluded.", ""]

    # ---------------------------------------------------------------- headline
    L += ["## Headline metrics", "",
          "| Metric | Agent | Baseline | Δ (agent − baseline) |", "|---|---:|---:|---:|"]
    if m == "recall":
        acc_rows = [
            (f"**Accuracy** (recall ≥ {RECALL_PASS} and no contradiction)", "accuracy_pct", "%"),
            ("Mean key-point recall", "mean_recall", ""),
            (f"Accuracy, recall ≥ {RECALL_PASS} only (ignoring contradictions)", "recall_only_accuracy_pct", "%"),
            ("Answers with ≥ 1 contradiction", "with_contradiction", ""),
        ]
    else:
        acc_rows = [("**Accuracy** (% scored ≥ 4)", "accuracy_pct", "%"),
                    ("Mean judge score (1–5)", "mean_score", "")]
    rows = acc_rows + [
        ("**Avg turns** (model calls in the loop)", "avg_turns", ""),
        ("Avg tool calls", "avg_tool_calls", ""),
        ("Mean latency", "mean_latency_s", " s"),
        ("p50 latency", "p50_latency_s", " s"),
        ("**p95 latency**", "p95_latency_s", " s"),
        ("**Avg tokens** per question (prompt + completion)", "avg_total_tokens", ""),
        ("— avg prompt tokens", "avg_prompt_tokens", ""),
        ("— avg completion tokens", "avg_completion_tokens", ""),
        ("— avg embedding tokens (RAG queries)", "avg_embedding_tokens", ""),
        ("Runs that errored", "errors", ""),
    ]
    for label, key, unit in rows:
        av, bv = a[key], b[key]
        if av is None or bv is None:
            delta = ""
        elif isinstance(av, int) and isinstance(bv, int):
            delta = f"{av - bv:+,}"
        else:
            delta = f"{av - bv:+,.3f}" if key == "mean_recall" else f"{av - bv:+,.2f}"
        d_unit = " pp" if unit == "%" else unit
        L.append(f"| {label} | {fmt(av, unit)} | {fmt(bv, unit)} | {delta}{d_unit if delta else ''} |")
    ratio_tok = a["avg_total_tokens"] / max(b["avg_total_tokens"], 1)
    ratio_p95 = a["p95_latency_s"] / max(b["p95_latency_s"], 1e-9)
    L += ["", f"Cost of the agent loop: **{ratio_tok:.0f}×** the tokens and **{ratio_p95:.1f}×** the p95 latency "
              f"of the baseline.", ""]

    # ---------------------------------------------------------------- vs. 1-5 method
    if m == "recall":
        old_a = RESULTS_DIR / "agent_scored.jsonl"
        old_b = RESULTS_DIR / "baseline_scored.jsonl"
        if old_a.exists() and old_b.exists():
            oa, ob = read_jsonl(old_a), read_jsonl(old_b)
            sa, sb = summarize(oa), summarize(ob)
            L += ["## Compared with the holistic 1–5 scoring (same answers)", "",
                  "| Accuracy method | Agent | Baseline | Δ |", "|---|---:|---:|---:|",
                  f"| Holistic 1–5, pass = score ≥ {PASS_SCORE} | {sa['accuracy_pct']:.1f}% | {sb['accuracy_pct']:.1f}% | "
                  f"{sa['accuracy_pct'] - sb['accuracy_pct']:+.1f} pp |",
                  f"| Key-point recall ≥ {RECALL_PASS}, no contradiction | {a['accuracy_pct']:.1f}% | {b['accuracy_pct']:.1f}% | "
                  f"{a['accuracy_pct'] - b['accuracy_pct']:+.1f} pp |",
                  f"| Key-point recall ≥ {RECALL_PASS} only | {a['recall_only_accuracy_pct']:.1f}% | "
                  f"{b['recall_only_accuracy_pct']:.1f}% | "
                  f"{a['recall_only_accuracy_pct'] - b['recall_only_accuracy_pct']:+.1f} pp |", ""]
            olda = {r["id"]: r["judge"]["score"] >= PASS_SCORE for r in oa}
            both = sum(1 for r in agent if r["judge"]["passed"] and olda[r["id"]])
            only_old = [r["id"] for r in agent if not r["judge"]["passed"] and olda[r["id"]]]
            only_new = [r["id"] for r in agent if r["judge"]["passed"] and not olda[r["id"]]]
            neither = sum(1 for r in agent if not r["judge"]["passed"] and not olda[r["id"]])
            L += [f"Agent agreement between the two methods: pass under both **{both}**, fail under both **{neither}**, "
                  f"pass only under 1–5: **{len(only_old)}** ({', '.join(f'Q{i}' for i in only_old) or '—'}), "
                  f"pass only under recall: **{len(only_new)}** ({', '.join(f'Q{i}' for i in only_new) or '—'}).", "",
                  "Recall is stricter: a 1–5 judge gives a 4 for \"covers the main points\", while recall demands "
                  f"≥ {int(RECALL_PASS * 100)}% of the specific key points (drill names, numbers, cues).", ""]

    # ---------------------------------------------------------------- distribution
    if m == "recall":
        bins = [(0.0, 0.2, "0–0.19"), (0.2, 0.4, "0.20–0.39"), (0.4, 0.6, "0.40–0.59"),
                (0.6, 0.8, "0.60–0.79"), (0.8, 1.01, "0.80–1.00")]
        L += ["## Recall distribution", "", "| Recall | Agent | Baseline |", "|---|---:|---:|"]
        for lo, hi, name in reversed(bins):
            L.append(f"| {name} | {sum(lo <= value(r, m) < hi for r in agent)} | "
                     f"{sum(lo <= value(r, m) < hi for r in base)} |")
    else:
        L += ["## Score distribution", "", "| Score | Agent | Baseline |", "|---:|---:|---:|"]
        ca, cb = Counter(value(r, m) for r in agent), Counter(value(r, m) for r in base)
        for s in range(5, 0, -1):
            L.append(f"| {s} | {ca[s]} | {cb[s]} |")
    L.append("")

    # ---------------------------------------------------------------- by category
    vname = "mean recall" if m == "recall" else "mean score"
    L += ["## Accuracy by question category", "",
          f"| Category | n | Agent acc. | Baseline acc. | Agent {vname} | Baseline {vname} |",
          "|---|---:|---:|---:|---:|---:|"]
    for name, ids in CATEGORIES:
        ar = [r for r in agent if r["id"] in ids]
        br = [r for r in base if r["id"] in ids]
        if not ar:
            continue
        acc = lambda rs: 100 * sum(passed(r, m) for r in rs) / len(rs)
        mean = lambda rs: np.mean([value(r, m) for r in rs])
        L.append(f"| {name} | {len(ar)} | {acc(ar):.0f}% | {acc(br):.0f}% | {mean(ar):.2f} | {mean(br):.2f} |")
    L.append("")

    # ---------------------------------------------------------------- contradictions
    if m == "recall":
        decided = [(sysname, r) for sysname, rs in (("Agent", agent), ("Baseline", base)) for r in rs
                   if r["judge"]["contradictions"] and r["judge"]["recall"] >= RECALL_PASS]
        L += ["## Contradictions that decided pass/fail", "",
              f"These answers reached recall ≥ {RECALL_PASS} but failed because the judge flagged a contradiction. "
              "Review them: the judge was told that extra advice not in the key points, and numbers labeled with a "
              "different season, are *not* contradictions.", ""]
        if decided:
            L += ["| System | # | Recall | Contradiction flagged |", "|---|---:|---:|---|"]
            for sysname, r in decided:
                j = r["judge"]
                L.append(f"| {sysname} | {r['id']} | {j['covered']}/{j['total']} | "
                         f"{cut(' / '.join(j['contradictions']), 260)} |")
        else:
            L.append("None.")
        L.append("")

    # ---------------------------------------------------------------- time / tokens
    turn_s = np.mean([sum(c["seconds"] for c in r["calls"] if c["kind"] == "agent_turn") for r in agent])
    val_s = np.mean([sum(c["seconds"] for c in r["calls"] if c["kind"] == "validator_judge") for r in agent])
    emb_s = np.mean([sum(c["seconds"] for c in r["calls"] if c["kind"] == "embedding") for r in agent])
    other_s = a["mean_latency_s"] - turn_s - val_s - emb_s
    val_tok = np.mean([sum(c["prompt_tokens"] + c["completion_tokens"] for c in r["calls"]
                           if c["kind"] == "validator_judge") for r in agent])
    tools = Counter(t for r in agent for t in r.get("tools_used", []))
    revised = sum(1 for r in agent if sum(t["type"] == "validation" for t in r.get("trace", [])) > 1)
    still_issues = sum(1 for r in agent if any(i.get("severity") == "error"
                                               for i in r.get("validation_issues") or []))
    L += ["## Where the agent's time and tokens go", "",
          "| Component (mean per question) | Seconds | Share |", "|---|---:|---:|",
          f"| ReAct model turns (`{a_model}`) | {turn_s:.2f} | {100 * turn_s / a['mean_latency_s']:.0f}% |",
          f"| Validator's claim-check LLM call | {val_s:.2f} | {100 * val_s / a['mean_latency_s']:.0f}% |",
          f"| Query embeddings | {emb_s:.2f} | {100 * emb_s / a['mean_latency_s']:.0f}% |",
          f"| Local tools, validation code, rendering | {other_s:.2f} | {100 * other_s / a['mean_latency_s']:.0f}% |",
          "",
          f"- Validator claim-check uses on average **{val_tok:,.0f}** of the {a['avg_total_tokens']:,} tokens per question.",
          f"- Tool calls: " + ", ".join(f"`{k}` ×{v}" for k, v in tools.most_common()) + ".",
          f"- Answers revised after a failed validation: **{revised}/{a['n']}**; "
          f"answers delivered with unresolved error-severity validation issues: **{still_issues}/{a['n']}**.", ""]

    # ---------------------------------------------------------------- per question
    legend = ("covered/total key points; ✓ pass, ✗ fail, ⚑ contradiction flagged" if m == "recall"
              else "judge score 1–5; ⚠ below pass")
    L += ["## Per-question results", "", f"*Accuracy cells: {legend}.*", "",
          "| # | Question | Agent | Baseline | Agent turns | Agent tools | Agent s | Base s | Agent tok | Base tok |",
          "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    bmap = {r["id"]: r for r in base}
    for r in agent:
        q = bmap[r["id"]]
        L.append(f"| {r['id']} | {cut(r['question'], 70)} | {cell(r, m)} | {cell(q, m)} | "
                 f"{r['turns']} | {r.get('tool_calls', 0)} | {r['latency_s']:.1f} | {q['latency_s']:.1f} | "
                 f"{r['usage']['total_tokens']:,} | {q['usage']['total_tokens']:,} |")
    L.append("")

    L += ["## Agent questions that failed", ""]
    for r in agent:
        if passed(r, m):
            continue
        j = r["judge"]
        if m == "recall":
            missing = [p["point"] for p in j["points"] if p["status"] != "covered"]
            L.append(f"- **Q{r['id']}** (recall {j['covered']}/{j['total']}"
                     + (", contradiction" if j["contradictions"] else "") + f") {r['question']}  \n"
                     f"  Missing: {cut('; '.join(missing), 300) or '—'}")
        else:
            L.append(f"- **Q{r['id']}** ({j['score']}/5) {r['question']}  \n  Judge: {j.get('reason', '')}")
    L.append("")

    analysis = RESULTS_DIR / "failure_analysis.md"
    if analysis.exists():
        L += [analysis.read_text(encoding="utf-8").strip(), ""]

    L += ["## Caveats", "",
          "- One run per question, so p95 over 50 samples is roughly the 3rd-slowest question and is sensitive to API jitter.",
          "- The golden answers were written from the same coaching notes the agent retrieves from, so this "
          "benchmark measures faithfulness to *this* coach's teaching. The no-RAG baseline cannot know those specifics; "
          "its low score is expected, and the gap is the value of retrieval + tools, not of the model alone.",
          "- The agent and the baseline use different models (`gpt-5.4-mini` vs. `gpt-4.1-mini`), so the comparison "
          "mixes model quality with architecture."]
    if m == "recall":
        L += ["- Recall depends on how the golden answers were split into key points (3–8 each, extracted by `gpt-5.4`). "
              "Long golden answers with many specifics (e.g. Q38's eight statistics) are harder to reach 0.6 on. "
              "The list is frozen in `eval/key_points.json` and can be edited; re-run `judge.py --method recall` after editing.",
              "- Key points reward the coach's exact drill choices: an answer that recommends a different drill from the "
              "same knowledge base misses that key point even if the drill is reasonable."]
    else:
        L += ["- The judge only sees the reference, not the knowledge base or the Savant CSV. It sometimes marks correct "
              "content as \"unsupported\" because it is not in the reference. For example, in Q40/Q41 the agent quotes real "
              "2026 Savant numbers, while the reference uses older-season numbers. Some 3/5 scores may be strict."]
    L += ["- LLM-judge verdicts are one model's opinion; per-question verdicts (with each key point's status for "
          "the recall method) are in `eval/results/*_scored*.jsonl` for spot checks.", ""]

    out = RESULTS_DIR / f"report{suffix}.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
