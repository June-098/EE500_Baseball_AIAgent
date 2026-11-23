#!/usr/bin/env python3
"""Compare two sets of 3 holistic-scored agent runs on the 50 golden_set tasks.

    python eval/compare_runs.py results results/fix_a --names "Original" "Fix A" \
        --latency-runs-a 1 3 --out results/fix_a/comparison.md
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from common import EVAL_DIR, PASS_SCORE, read_jsonl, run_suffix


def load(folder: Path, runs):
    return {r: {row["id"]: row for row in read_jsonl(folder / f"agent_scored{run_suffix(r)}.jsonl")} for r in runs}


def stats(data, runs, lat_runs):
    ids = sorted(set.intersection(*(set(d) for d in data.values())))
    passed = {i: [data[r][i]["judge"]["score"] >= PASS_SCORE for r in runs] for i in ids}
    per_run = [100 * np.mean([passed[i][k] for i in ids]) for k in range(len(runs))]
    rows = [data[r][i] for r in runs for i in ids]
    lat = np.array([data[r][i]["latency_s"] for r in lat_runs for i in ids])
    return ids, passed, {
        "per_run": per_run, "mean": np.mean(per_run), "sd": np.std(per_run, ddof=1),
        "mean_score": np.mean([r["judge"]["score"] for r in rows]),
        "pass_at": 100 * np.mean([any(v) for v in passed.values()]),
        "pass_all": 100 * np.mean([all(v) for v in passed.values()]),
        "unstable": sum(0 < sum(v) < len(runs) for v in passed.values()),
        "turns": np.mean([r["turns"] for r in rows]),
        "tools": np.mean([r.get("tool_calls", 0) for r in rows]),
        "rag": np.mean([sum(t == "RAG_Retrieval" for t in r.get("tools_used", [])) for r in rows]),
        "lat_mean": lat.mean(), "lat_p95": np.percentile(lat, 95),
        "tokens": np.mean([r["usage"]["total_tokens"] for r in rows]),
        "errors": sum(1 for r in rows if r.get("error")),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a"); p.add_argument("b")
    p.add_argument("--names", nargs=2, default=["Original", "Fixed"])
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--latency-runs-a", type=int, nargs="*")
    p.add_argument("--latency-runs-b", type=int, nargs="*")
    p.add_argument("--out")
    a = p.parse_args()
    runs = list(range(1, a.runs + 1))
    fa, fb = EVAL_DIR / a.a, EVAL_DIR / a.b
    ia, pa, A = stats(load(fa, runs), runs, a.latency_runs_a or runs)
    ib, pb, B = stats(load(fb, runs), runs, a.latency_runs_b or runs)
    ids = sorted(set(ia) & set(ib))
    na, nb = a.names
    k = len(runs)
    fmt = lambda x: f"{x:.1f}%"
    L = [f"# {nb} vs {na}: 50 golden_set tasks, {k} runs each", "",
         f"Holistic grader (gpt-5.4, score 1-5 against the golden answer or rubric); pass = score >= {PASS_SCORE}.", "",
         f"| Metric | {na} | {nb} | Change |", "|---|---:|---:|---:|"]
    for r in range(k):
        L.append(f"| Accuracy, run {r + 1} | {fmt(A['per_run'][r])} | {fmt(B['per_run'][r])} | |")
    L += [f"| **Mean accuracy (pass@1)** | **{A['mean']:.1f}%** (sd {A['sd']:.1f}) | **{B['mean']:.1f}%** (sd {B['sd']:.1f}) | {B['mean'] - A['mean']:+.1f} pp |",
          f"| Mean score (1-5) | {A['mean_score']:.2f} | {B['mean_score']:.2f} | {B['mean_score'] - A['mean_score']:+.2f} |",
          f"| pass@{k} | {A['pass_at']:.0f}% | {B['pass_at']:.0f}% | {B['pass_at'] - A['pass_at']:+.0f} pp |",
          f"| pass^{k} | {A['pass_all']:.0f}% | {B['pass_all']:.0f}% | {B['pass_all'] - A['pass_all']:+.0f} pp |",
          f"| Tasks with changing outcome | {A['unstable']} | {B['unstable']} | |",
          f"| Avg turns | {A['turns']:.2f} | {B['turns']:.2f} | {B['turns'] - A['turns']:+.2f} |",
          f"| Avg RAG searches | {A['rag']:.2f} | {B['rag']:.2f} | {B['rag'] - A['rag']:+.2f} |",
          f"| Avg latency | {A['lat_mean']:.2f} s | {B['lat_mean']:.2f} s | {B['lat_mean'] - A['lat_mean']:+.2f} s |",
          f"| p95 latency | {A['lat_p95']:.2f} s | {B['lat_p95']:.2f} s | {B['lat_p95'] - A['lat_p95']:+.2f} s |",
          f"| Avg tokens | {A['tokens']:,.0f} | {B['tokens']:,.0f} | {100 * (B['tokens'] / A['tokens'] - 1):+.0f}% |",
          f"| Errors | {A['errors']} | {B['errors']} | |", "",
          f"Latency for {na} uses runs {a.latency_runs_a or runs}; for {nb}, runs {a.latency_runs_b or runs}.", ""]
    # paired view: tasks whose pass count changed
    better = [i for i in ids if sum(pb[i]) > sum(pa[i])]
    worse = [i for i in ids if sum(pb[i]) < sum(pa[i])]
    L += ["## Tasks whose pass count changed", "",
          f"Passed in more runs: **{len(better)}** tasks. Passed in fewer runs: **{len(worse)}** tasks.", "",
          f"| Task | {na} | {nb} |", "|---:|:---:|:---:|"]
    pf = lambda v: "".join("P" if x else "F" for x in v)
    for i in sorted(better + worse):
        L.append(f"| {i} | {pf(pa[i])} | {pf(pb[i])} |")
    # sign test on per-task pass counts
    from math import comb
    n = len(better) + len(worse)
    if n:
        kk = max(len(better), len(worse))
        pval = min(1.0, 2 * sum(comb(n, j) for j in range(kk, n + 1)) / 2 ** n)
        L += ["", f"Two-sided sign test over the {n} changed tasks: p = {pval:.3f}."]
    text = "\n".join(L) + "\n"
    print(text)
    if a.out:
        Path(EVAL_DIR / a.out).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
