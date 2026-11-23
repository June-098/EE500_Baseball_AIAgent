#!/usr/bin/env python3
"""Benchmark the agent and a gpt-5.4-mini baseline on all of golden_questions_english_qa_V2.md.

    python eval/v2_benchmark.py run agent        # sequential, resumable
    python eval/v2_benchmark.py run baseline
    python eval/v2_benchmark.py grade agent      # holistic 1-5 grader (gpt-5.4)
    python eval/v2_benchmark.py grade baseline
    python eval/v2_benchmark.py report           # -> eval/results/v2/report_v2.md

Accuracy uses the holistic rule only: pass = grader score >= 4 against the V2 golden answer.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import PASS_SCORE, REFERENCE_PATH, RESULTS_DIR, CountingClient, UsageRecorder, read_jsonl, write_jsonl
from judge import JUDGE_MODEL, JUDGE_PROMPT

OUT_DIR = RESULTS_DIR / "v2"
BASELINE_MODEL = "gpt-5.4-mini"
BASELINE_SYSTEM = ("You are an expert baseball hitting coach. "
                   "Answer the hitter's question clearly and accurately.")


def load_v2() -> list[dict]:
    items = []
    for block in re.split(r"\n---+\n", REFERENCE_PATH.read_text(encoding="utf-8")):
        m = re.search(r"^Q(\d+)\.\s*(.+?)\n+A\.\s*(.*)$", block.strip(), re.S | re.M)
        if m:
            items.append({"id": int(m.group(1)), "question": " ".join(m.group(2).split()),
                          "reference": m.group(3).strip()})
    ids = [i["id"] for i in items]
    assert len(ids) == len(set(ids)), "duplicate question numbers in V2 file"
    return sorted(items, key=lambda i: i["id"])


# ---------------------------------------------------------------- run
def agent_runner(recorder):
    import agent as agent_mod
    import rag_index

    real = rag_index.openai_client
    rag_index.openai_client = lambda: CountingClient(real(), recorder)
    bot = agent_mod.BaseballAgent(client=CountingClient(real(), recorder))
    status = bot.index_status()
    if not status["ok"]:
        raise SystemExit("RAG index unavailable: " + "; ".join(status["reasons"]))

    def run(q):
        r = bot.run(q)
        return {"answer": r.answer, "model": bot.model, "steps": r.steps,
                "tool_calls": sum(t["type"] == "tool" for t in r.trace),
                "tools_used": [t["name"] for t in r.trace if t["type"] == "tool"],
                "answer_type": r.draft.get("answer_type"),
                "validation_status": (r.validation or {}).get("status"), "trace": r.trace}
    return run


def baseline_runner(recorder):
    import rag_index

    client = CountingClient(rag_index.openai_client(), recorder)

    def run(q):
        resp = client.chat.completions.create(  # gpt-5.x rejects a custom temperature
            model=BASELINE_MODEL,
            messages=[{"role": "system", "content": BASELINE_SYSTEM}, {"role": "user", "content": q}])
        return {"answer": resp.choices[0].message.content, "model": BASELINE_MODEL, "steps": 1, "tool_calls": 0}
    return run


def run(system: str, limit: int | None) -> None:
    items = load_v2()[:limit]
    out = OUT_DIR / f"{system}_answers.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in read_jsonl(out)} if out.exists() else set()
    recorder = UsageRecorder()
    runner = (agent_runner if system == "agent" else baseline_runner)(recorder)
    for it in items:
        if it["id"] in done:
            continue
        recorder.reset()
        t0 = time.perf_counter()
        try:
            row, error = runner(it["question"]), None
        except Exception as exc:
            row, error = {"answer": "", "steps": 0, "tool_calls": 0}, f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        latency = time.perf_counter() - t0
        usage = recorder.totals()
        row = {"id": it["id"], "question": it["question"], "system": system, "latency_s": round(latency, 3),
               "turns": usage["model_turns"], "usage": usage, "calls": recorder.calls, "error": error, **row}
        with out.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"[{system}] Q{it['id']:>3} {latency:6.1f}s turns={row['turns']} tools={row['tool_calls']} "
              f"tokens={usage['total_tokens']}" + (f" ERROR {error}" if error else ""), flush=True)


# ---------------------------------------------------------------- grade
def grade(system: str, workers: int) -> None:
    from rag_index import openai_client

    client = openai_client()
    refs = {i["id"]: i for i in load_v2()}
    rows = read_jsonl(OUT_DIR / f"{system}_answers.jsonl")

    def one(row):
        if row.get("error") or not row.get("answer"):
            return {"score": 1, "reason": f"No answer produced ({row.get('error')}).", "errors": ["no answer"]}
        payload = {"QUESTION": row["question"], "REFERENCE_KIND": "reference",
                   "REFERENCE": refs[row["id"]]["reference"], "CANDIDATE": row["answer"]}
        for attempt in range(3):
            try:
                resp = client.chat.completions.create(
                    model=JUDGE_MODEL, response_format={"type": "json_object"},
                    messages=[{"role": "system", "content": JUDGE_PROMPT},
                              {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}])
                v = json.loads(resp.choices[0].message.content)
                v["score"] = max(1, min(5, int(v.get("score", 1))))
                return v
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(2)

    with ThreadPoolExecutor(workers) as pool:
        verdicts = list(pool.map(one, rows))
    for row, v in zip(rows, verdicts):
        row["judge"] = {"model": JUDGE_MODEL, "method": "holistic", **v}
    rows.sort(key=lambda r: r["id"])
    write_jsonl(OUT_DIR / f"{system}_scored.jsonl", rows)
    acc = 100 * np.mean([r["judge"]["score"] >= PASS_SCORE for r in rows])
    print(f"{system}: {len(rows)} graded, accuracy {acc:.1f}%")


# ---------------------------------------------------------------- report
def stats(rows):
    s = np.array([r["judge"]["score"] for r in rows])
    lat = np.array([r["latency_s"] for r in rows])
    return {"n": len(rows), "acc": 100 * np.mean(s >= PASS_SCORE), "mean_score": s.mean(),
            "dist": {k: int((s == k).sum()) for k in range(5, 0, -1)},
            "turns": np.mean([r["turns"] for r in rows]), "tools": np.mean([r.get("tool_calls", 0) for r in rows]),
            "lat_mean": lat.mean(), "lat_p50": np.percentile(lat, 50), "lat_p95": np.percentile(lat, 95),
            "tokens": np.mean([r["usage"]["total_tokens"] for r in rows]),
            "prompt": np.mean([r["usage"]["prompt_tokens"] for r in rows]),
            "completion": np.mean([r["usage"]["completion_tokens"] for r in rows]),
            "errors": sum(1 for r in rows if r.get("error"))}


def report() -> None:
    A = {r["id"]: r for r in read_jsonl(OUT_DIR / "agent_scored.jsonl")}
    B = {r["id"]: r for r in read_jsonl(OUT_DIR / "baseline_scored.jsonl")}
    ids = sorted(set(A) & set(B))
    a, b = stats([A[i] for i in ids]), stats([B[i] for i in ids])
    sa = {i: A[i]["judge"]["score"] for i in ids}
    sb = {i: B[i]["judge"]["score"] for i in ids}
    both = sum(sa[i] >= 4 and sb[i] >= 4 for i in ids)
    only_a = [i for i in ids if sa[i] >= 4 > sb[i]]
    only_b = [i for i in ids if sb[i] >= 4 > sa[i]]
    neither = sum(sa[i] < 4 and sb[i] < 4 for i in ids)
    wins = sum(sa[i] > sb[i] for i in ids); ties = sum(sa[i] == sb[i] for i in ids); losses = len(ids) - wins - ties

    L = [f"# V2 benchmark: agent vs. gpt-5.4-mini baseline ({len(ids)} questions)", "",
         f"Questions: all Q&A pairs in `golden_questions_english_qa_V2.md`, one run each, asked one at a time "
         f"with no chat history. Grader: {JUDGE_MODEL}, holistic 1-5 score against the V2 golden answer; "
         f"**pass = score >= {PASS_SCORE}**. Grader calls are not counted in tokens or latency.", "",
         "- **Agent**: `BaseballAgent` (gpt-5.4-mini, ReAct loop with RAG + stats tools + answer validator).",
         f"- **Baseline**: {BASELINE_MODEL}, one call, no tools or retrieval, system prompt \"{BASELINE_SYSTEM}\"", "",
         "## Headline", "", "| Metric | Agent | Baseline | Difference |", "|---|---:|---:|---:|",
         f"| **Accuracy** (score >= 4) | **{a['acc']:.1f}%** | **{b['acc']:.1f}%** | {a['acc'] - b['acc']:+.1f} pp |",
         f"| Mean score (1-5) | {a['mean_score']:.2f} | {b['mean_score']:.2f} | {a['mean_score'] - b['mean_score']:+.2f} |",
         f"| **Avg turns** (model calls in the loop) | **{a['turns']:.2f}** | **{b['turns']:.2f}** | {a['turns'] - b['turns']:+.2f} |",
         f"| Avg tool calls | {a['tools']:.2f} | {b['tools']:.2f} | |",
         f"| **Avg latency** | **{a['lat_mean']:.2f} s** | **{b['lat_mean']:.2f} s** | {a['lat_mean'] / b['lat_mean']:.1f}x |",
         f"| p50 latency | {a['lat_p50']:.2f} s | {b['lat_p50']:.2f} s | |",
         f"| p95 latency | {a['lat_p95']:.2f} s | {b['lat_p95']:.2f} s | |",
         f"| Avg tokens (prompt + completion) | {a['tokens']:,.0f} | {b['tokens']:,.0f} | {a['tokens'] / b['tokens']:.0f}x |",
         f"| Errors | {a['errors']} | {b['errors']} | |", "",
         "## Score distribution", "", "| Score | Agent | Baseline |", "|---:|---:|---:|"]
    L += [f"| {k} | {a['dist'][k]} | {b['dist'][k]} |" for k in range(5, 0, -1)]
    L += ["", "## Head to head", "",
          f"- Per question, the agent scored higher on **{wins}**, tied on **{ties}**, lower on **{losses}**.",
          f"- Both pass: {both}. Agent only: {len(only_a)}. Baseline only: {len(only_b)}. Neither: {neither}.",
          f"- Baseline-only passes: {', '.join(f'Q{i}' for i in only_b) or 'none'}.", ""]
    at = {}
    for i in ids:
        at[A[i].get("answer_type") or "?"] = at.get(A[i].get("answer_type") or "?", 0) + 1
    L += ["## Agent answer types", "", "| answer_type | Count | Pass rate |", "|---|---:|---:|"]
    for t, n in sorted(at.items(), key=lambda x: -x[1]):
        p = 100 * np.mean([sa[i] >= 4 for i in ids if (A[i].get("answer_type") or "?") == t])
        L.append(f"| {t} | {n} | {p:.0f}% |")
    L += ["", "## Per question", "", "| Q | Question | Agent | Baseline | Agent turns | Agent s | Baseline s |",
          "|---:|---|---:|---:|---:|---:|---:|"]
    for i in ids:
        q = A[i]["question"].replace("|", "/")
        q = q if len(q) <= 70 else q[:67] + "..."
        L.append(f"| {i} | {q} | {sa[i]} | {sb[i]} | {A[i]['turns']} | {A[i]['latency_s']:.1f} | {B[i]['latency_s']:.1f} |")
    L += ["", "## Agent failures (score <= 3)", "", "| Q | Score | Grader's reason |", "|---:|---:|---|"]
    for i in ids:
        if sa[i] < 4:
            L.append(f"| {i} | {sa[i]} | {A[i]['judge'].get('reason', '').replace('|', '/')} |")
    L += ["", "## Caveats", "",
          "- One run per system. The earlier 3-run study on 50 tasks found the holistic pass/fail of ~28% of "
          "tasks changes between runs, so differences of a few points are within run-to-run noise.",
          "- The grader is an LLM and compares against one golden answer; correct advice phrased differently "
          "can lose points.",
          "- The golden answers come from the same coaching material the agent retrieves from, which favours "
          "the agent over a model answering from general knowledge.",
          "- Latency is wall clock including network time to the OpenAI API; runs were sequential."]
    path = OUT_DIR / "report_v2.md"
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:22]))
    print(f"\nwrote {path}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["run", "grade", "report"])
    p.add_argument("system", nargs="?", choices=["agent", "baseline"])
    p.add_argument("--limit", type=int)
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args()
    if a.step == "run":
        run(a.system, a.limit)
    elif a.step == "grade":
        grade(a.system, a.workers)
    else:
        report()


if __name__ == "__main__":
    main()
