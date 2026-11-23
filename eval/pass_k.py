#!/usr/bin/env python3
"""pass@k / pass^k over repeated agent runs, under both accuracy rules.

    python eval/pass_k.py            # k = 3 -> eval/results/report_pass_k.md

Run r's scored files: agent_scored{_runR}.jsonl (holistic 1-5) and
agent_scored_recall{_runR}.jsonl (key-point recall); run 1 has no suffix.

pass@k = share of tasks where at least 1 of k runs passes.
pass^k = share of tasks where all k runs pass.
A task is "unstable" when its pass/fail outcome differs across runs.

If agent_rejudge_*_run1.jsonl exist (run 1's answers scored a second time),
a judge-consistency section shows how many flips the judge alone causes.
"""

from __future__ import annotations

import argparse
from datetime import date

import numpy as np

from common import PASS_SCORE, RECALL_PASS, RESULTS_DIR, read_jsonl, run_suffix

CATEGORIES = [
    ("Concepts & mechanics", range(1, 10)),
    ("Pitch types & approach", range(10, 19)),
    ("Fault diagnosis", range(19, 28)),
    ("Drills", range(28, 37)),
    ("Player case studies", range(37, 46)),
    ("Profile / dataset / abstain", range(46, 51)),
]
METHODS = {
    "recall": ("Key-point recall", "scored_recall", f"recall ≥ {RECALL_PASS} and no contradiction"),
    "score": ("Holistic 1–5", "scored", f"judge score ≥ {PASS_SCORE}"),
}


def passed(judge: dict, method: str) -> bool:
    return judge["passed"] if method == "recall" else judge["score"] >= PASS_SCORE


def label(judge: dict, method: str) -> str:
    ok = "✓" if passed(judge, method) else "✗"
    if method == "recall":
        return f"{ok} {judge['covered']}/{judge['total']}" + ("⚑" if judge["contradictions"] else "")
    return f"{ok} {judge['score']}"


def cut(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def load(method: str, k: int) -> list[dict[int, dict]]:
    """[run -> {id: row}] for runs 1..k."""
    stem = METHODS[method][1]
    return [{r["id"]: r for r in read_jsonl(RESULTS_DIR / f"agent_{stem}{run_suffix(run)}.jsonl")}
            for run in range(1, k + 1)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("-k", type=int, default=3)
    parser.add_argument("--latency-exclude", type=int, nargs="*", default=[],
                        help="run numbers whose latency is unreliable (e.g. API slowdown); adds a clean pooled column")
    args = parser.parse_args()
    k = args.k

    runs = {m: load(m, k) for m in METHODS}
    ids = sorted(runs["recall"][0])
    questions = {i: runs["recall"][0][i]["question"] for i in ids}
    n = len(ids)
    outcome = {m: {i: [passed(runs[m][r][i]["judge"], m) for r in range(k)] for i in ids} for m in METHODS}

    def stats(m, subset=None):
        sel = [i for i in ids if subset is None or i in subset]
        o = outcome[m]
        per_run = [100 * sum(o[i][r] for i in sel) / len(sel) for r in range(k)]
        return {
            "per_run": per_run,
            "pass1": float(np.mean(per_run)),
            "pass_at_k": 100 * sum(any(o[i]) for i in sel) / len(sel),
            "pass_pow_k": 100 * sum(all(o[i]) for i in sel) / len(sel),
            "never": sum(not any(o[i]) for i in sel),
            "unstable": [i for i in sel if 0 < sum(o[i]) < k],
        }

    S = {m: stats(m) for m in METHODS}
    first = runs["recall"][0][ids[0]]
    L: list[str] = [
        f"# Agent consistency over {k} runs: pass@{k} and pass^{k}", "",
        f"*Generated {date.today().isoformat()} · agent `{first.get('model', '?')}` · {n} golden questions × {k} runs "
        f"= {n * k} agent runs · judge `{first['judge']['model']}`*", "",
        f"Run 1 is the original evaluation run; runs 2–{k} are fresh, independent runs with the same code, model "
        "and settings (each question asked on its own, sequentially). Every run's answers were scored under both "
        "accuracy rules:", "",
        *(f"- **{name}**: pass = {rule}" for name, _, rule in METHODS.values()), "",
        f"- **pass@{k}**: the task passes in *at least one* of the {k} runs (can the agent get it right?).",
        f"- **pass^{k}**: the task passes in *all* {k} runs (can you rely on it?).",
        "- **Unstable task**: passes in some runs and fails in others.", "",
        "## Headline", "",
        "| Metric | " + " | ".join(METHODS[m][0] for m in METHODS) + " |",
        "|---|" + "---:|" * len(METHODS),
    ]
    for r in range(k):
        L.append(f"| Accuracy, run {r + 1} | " + " | ".join(f"{S[m]['per_run'][r]:.0f}%" for m in METHODS) + " |")
    L += [
        f"| Mean accuracy (pass@1) | " + " | ".join(
            f"{S[m]['pass1']:.1f}% ± {np.std(S[m]['per_run'], ddof=1):.1f}" for m in METHODS) + " |",
        f"| **pass@{k}** (≥ 1 of {k} passes) | " + " | ".join(f"**{S[m]['pass_at_k']:.0f}%**" for m in METHODS) + " |",
        f"| **pass^{k}** (all {k} pass) | " + " | ".join(f"**{S[m]['pass_pow_k']:.0f}%**" for m in METHODS) + " |",
        f"| Gap pass@{k} − pass^{k} | " + " | ".join(
            f"{S[m]['pass_at_k'] - S[m]['pass_pow_k']:.0f} pp" for m in METHODS) + " |",
        f"| Unstable tasks | " + " | ".join(f"{len(S[m]['unstable'])} / {n}" for m in METHODS) + " |",
        f"| Tasks that never pass | " + " | ".join(f"{S[m]['never']} / {n}" for m in METHODS) + " |",
        "",
        f"The gap between pass@{k} and pass^{k} is the share of tasks the agent *can* solve but not *reliably*. "
        "± is the sample standard deviation of accuracy across runs.", "",
    ]

    # ------------------------------------------------------------ categories
    L += ["## By question category", "",
          "| Category | n | " + " | ".join(f"{METHODS[m][0]} pass@{k} | pass^{k}" for m in METHODS) + " |",
          "|---|---:|" + "---:|---:|" * len(METHODS)]
    for name, rng in CATEGORIES:
        sub = [i for i in ids if i in rng]
        cells = []
        for m in METHODS:
            s = stats(m, sub)
            cells += [f"{s['pass_at_k']:.0f}%", f"{s['pass_pow_k']:.0f}%"]
        L.append(f"| {name} | {len(sub)} | " + " | ".join(cells) + " |")
    L.append("")

    # ------------------------------------------------------------ unstable list
    unstable = sorted(set(S["recall"]["unstable"]) | set(S["score"]["unstable"]))
    L += [f"## Tasks whose pass/fail outcome changes across runs ({len(unstable)})", "",
          "Recall cells: ✓/✗ then covered/total key points (⚑ = contradiction flagged). "
          "1–5 cells: ✓/✗ then judge score. *Unstable under* names the rule(s) under which the outcome flips. "
          "*Answer type* and *tools* come from the agent's own trace for each run.", "",
          "| # | Question | Unstable under | " + " | ".join(f"Recall r{r + 1}" for r in range(k)) + " | "
          + " | ".join(f"1–5 r{r + 1}" for r in range(k)) + " | Answer type per run | Tool calls per run |",
          "|---:|---|---|" + "---|" * (2 * k) + "---|---|"]
    for i in unstable:
        under = [METHODS[m][0] for m in METHODS if i in S[m]["unstable"]]
        rec = [label(runs["recall"][r][i]["judge"], "recall") for r in range(k)]
        sc = [label(runs["score"][r][i]["judge"], "score") for r in range(k)]
        rows = [runs["recall"][r][i] for r in range(k)]
        types = " / ".join(str(row.get("answer_type")) for row in rows)
        tools = " / ".join(str(row.get("tool_calls", 0)) for row in rows)
        L.append(f"| {i} | {cut(questions[i], 60)} | {', '.join(under)} | " + " | ".join(rec) + " | "
                 + " | ".join(sc) + f" | {types} | {tools} |")
    L.append("")

    # what drives the flips
    L += ["### What drives the flips", ""]
    for m in METHODS:
        flips = S[m]["unstable"]
        type_change = [i for i in flips if len({runs[m][r][i].get("answer_type") for r in range(k)}) > 1]
        if m == "recall":
            spread = [max(runs[m][r][i]["judge"]["recall"] for r in range(k))
                      - min(runs[m][r][i]["judge"]["recall"] for r in range(k)) for i in flips]
            contra = [i for i in flips if any(runs[m][r][i]["judge"]["contradictions"] for r in range(k))]
            near = [i for i in flips if all(abs(runs[m][r][i]["judge"]["recall"] - RECALL_PASS) <= 0.15
                                            or runs[m][r][i]["judge"]["contradictions"] for r in range(k))]
            L.append(f"- **{METHODS[m][0]}** ({len(flips)} unstable): answer type changed between runs in "
                     f"{len(type_change)} ({', '.join(f'Q{i}' for i in type_change) or '—'}); "
                     f"a contradiction flag appears in some run of {len(contra)}; "
                     f"{len(near)} sit within ±0.15 of the {RECALL_PASS} threshold in every run; "
                     f"mean recall swing across runs {np.mean(spread) if spread else 0:.2f}.")
        else:
            boundary = [i for i in flips if {runs[m][r][i]["judge"]["score"] for r in range(k)} <= {3, 4}]
            L.append(f"- **{METHODS[m][0]}** ({len(flips)} unstable): answer type changed between runs in "
                     f"{len(type_change)} ({', '.join(f'Q{i}' for i in type_change) or '—'}); "
                     f"{len(boundary)} only move between 3 and 4, i.e. right at the pass line.")
    L.append("")

    # ------------------------------------------------------------ judge consistency
    rj = {m: RESULTS_DIR / f"agent_rejudge_{METHODS[m][1]}_run1.jsonl" for m in METHODS}
    if all(p.exists() for p in rj.values()):
        L += ["## How much of this is the judge?", "",
              "Run 1's answers were scored a second time with the same judge and prompt. Any pass/fail change "
              "here comes from the judge alone, since the answers are identical.", "",
              "| Rule | Judge-only flips (same answers) | Unstable across agent runs |", "|---|---:|---:|"]
        for m in METHODS:
            again = {r["id"]: r for r in read_jsonl(rj[m])}
            flips = [i for i in ids if passed(again[i]["judge"], m) != outcome[m][i][0]]
            L.append(f"| {METHODS[m][0]} | {len(flips)} / {n} ({', '.join(f'Q{i}' for i in flips) or '—'}) | "
                     f"{len(S[m]['unstable'])} / {n} |")
        L += ["", "If the judge-only flips are close to the cross-run count, much of the apparent instability "
                  "is grading noise rather than the agent behaving differently.", ""]

    # ------------------------------------------------------------ cost over all runs
    rows_all = [runs["recall"][r][i] for r in range(k) for i in ids]
    lat = np.array([row["latency_s"] for row in rows_all])
    L += [f"## Turns, latency and tokens over all {n * k} runs", "",
          "| Metric | " + " | ".join(f"Run {r + 1}" for r in range(k)) + f" | All {n * k} |",
          "|---|" + "---:|" * (k + 1)]

    def per(fn):
        vals = [fn([runs["recall"][r][i] for i in ids]) for r in range(k)]
        return vals + [fn(rows_all)]
    metrics = [
        ("Avg turns", lambda rs: f"{np.mean([x['turns'] for x in rs]):.2f}"),
        ("Avg tool calls", lambda rs: f"{np.mean([x.get('tool_calls', 0) for x in rs]):.2f}"),
        ("Mean latency", lambda rs: f"{np.mean([x['latency_s'] for x in rs]):.2f} s"),
        ("p95 latency", lambda rs: f"{np.percentile([x['latency_s'] for x in rs], 95):.2f} s"),
        ("Avg tokens", lambda rs: f"{np.mean([x['usage']['total_tokens'] for x in rs]):,.0f}"),
        ("Runs that errored", lambda rs: f"{sum(1 for x in rs if x.get('error'))}"),
    ]
    clean_runs = [r for r in range(k) if r + 1 not in set(args.latency_exclude)]
    clean_rows = [runs["recall"][r][i] for r in clean_runs for i in ids]
    if args.latency_exclude:
        L[-2] += f" Runs {' + '.join(str(r + 1) for r in clean_runs)} ({len(clean_rows)}) |"
        L[-1] += "---:|"
    for name, fn in metrics:
        L.append(f"| {name} | " + " | ".join(per(fn)) + (f" | {fn(clean_rows)}" if args.latency_exclude else "")
                 + " |")
    L.append("")
    if args.latency_exclude:
        ex = ", ".join(str(r) for r in args.latency_exclude)
        clean_lat = [row["latency_s"] for row in clean_rows]
        L += [f"**Latency note (run {ex}):** run {ex}'s model calls were slow at the API, not in the agent. Single "
              "`gpt-5.4-mini` turns took 10–68 s instead of ~2 s; tools and local code were not slow. Its first ~7 questions "
              "overlapped with the judge re-scoring of run 1 on the same API key. The slowdown then lasted about 9 more "
              "minutes and cleared by question 22. Turns, tool calls, tokens and pass/fail are unaffected, but its latency "
              f"does not reflect the agent. **Use the clean pooled figures: mean {np.mean(clean_lat):.2f} s, "
              f"p95 {np.percentile(clean_lat, 95):.2f} s over {len(clean_rows)} runs.**", ""]
    else:
        L += [f"The pooled p95 over {n * k} runs ({np.percentile(lat, 95):.2f} s) is a steadier estimate than any "
              "single run's p95 over 50 samples.", ""]

    out = RESULTS_DIR / "report_pass_k.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {out}")
    for m in METHODS:
        s = S[m]
        print(f"{METHODS[m][0]:>17}: runs {[round(x) for x in s['per_run']]} pass@{k}={s['pass_at_k']:.0f}% "
              f"pass^{k}={s['pass_pow_k']:.0f}% unstable={len(s['unstable'])}")


if __name__ == "__main__":
    main()
