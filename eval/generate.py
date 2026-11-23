#!/usr/bin/env python3
"""Run a system on every golden question and save its answers + run metrics.

    python eval/generate.py agent              # ReAct agent (src/agent.py)
    python eval/generate.py baseline           # plain gpt-4.1-mini, one call, no tools
    python eval/generate.py agent --limit 3    # quick smoke test
    python eval/generate.py agent --ids 11 48  # only these golden ids

Each question runs on its own (no chat history), sequentially, so wall-clock
latency is not distorted by parallel requests. Rows are appended to
eval/results/<system>_answers.jsonl as they finish; re-running skips ids that
are already there (use --fresh to start over).
"""

from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

from common import RESULTS_DIR, CountingClient, UsageRecorder, load_golden, read_jsonl, run_suffix

BASELINE_MODEL = "gpt-4.1-mini"
BASELINE_SYSTEM = ("You are an expert baseball hitting coach. "
                   "Answer the hitter's question clearly and accurately.")


def make_agent_runner(recorder: UsageRecorder):
    import rag_index
    import agent as agent_mod

    real_client = rag_index.openai_client
    # RagIndex builds its own client for query embeddings; count those calls too.
    rag_index.openai_client = lambda: CountingClient(real_client(), recorder)
    bot = agent_mod.BaseballAgent(client=CountingClient(real_client(), recorder))
    status = bot.index_status()
    if not status["ok"]:
        raise SystemExit("RAG index unavailable: " + "; ".join(status["reasons"]))

    def run(question: str) -> dict:
        result = bot.run(question)
        return {
            "answer": result.answer,
            "model": bot.model,
            "steps": result.steps,
            "tool_calls": sum(1 for t in result.trace if t["type"] == "tool"),
            "tools_used": [t["name"] for t in result.trace if t["type"] == "tool"],
            "answer_type": result.draft.get("answer_type"),
            "validation_status": (result.validation or {}).get("status"),
            "validation_issues": (result.validation or {}).get("issues", []),
            "unverified_citations": result.unverified_citations,
            "sources": result.sources,
            "trace": result.trace,
        }

    return run


def make_baseline_runner(recorder: UsageRecorder):
    import rag_index

    client = CountingClient(rag_index.openai_client(), recorder)

    def run(question: str) -> dict:
        response = client.chat.completions.create(
            model=BASELINE_MODEL, temperature=0.2,
            messages=[{"role": "system", "content": BASELINE_SYSTEM},
                      {"role": "user", "content": question}])
        return {"answer": response.choices[0].message.content, "model": BASELINE_MODEL,
                "steps": 1, "tool_calls": 0}

    return run


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("system", choices=["agent", "baseline"])
    parser.add_argument("--limit", type=int)
    parser.add_argument("--ids", type=int, nargs="*")
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--run", type=int, default=1,
                        help="repeat index; run 1 -> <system>_answers.jsonl, run N -> <system>_answers_runN.jsonl")
    parser.add_argument("--out", default=str(RESULTS_DIR), help="results folder (default eval/results)")
    args = parser.parse_args()

    items = load_golden()
    if args.ids:
        items = [i for i in items if i["id"] in set(args.ids)]
    if args.limit:
        items = items[: args.limit]

    out = Path(args.out) / f"{args.system}_answers{run_suffix(args.run)}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.fresh and out.exists():
        out.unlink()
    done = {r["id"] for r in read_jsonl(out)} if out.exists() else set()

    recorder = UsageRecorder()
    runner = (make_agent_runner if args.system == "agent" else make_baseline_runner)(recorder)

    for item in items:
        if item["id"] in done:
            continue
        recorder.reset()
        start = time.perf_counter()
        try:
            row = runner(item["question"])
            error = None
        except Exception as exc:  # keep going; the row records the failure
            row, error = {"answer": "", "steps": 0, "tool_calls": 0}, f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        latency = time.perf_counter() - start
        usage = recorder.totals()
        row = {"id": item["id"], "question": item["question"], "system": args.system, "run": args.run,
               "latency_s": round(latency, 3), "turns": usage["model_turns"], "usage": usage,
               "calls": recorder.calls, "error": error, **row}
        with out.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"[{args.system} run{args.run}] Q{item['id']:>2} {latency:6.1f}s turns={row['turns']} "
              f"tools={row['tool_calls']} tokens={usage['total_tokens']}"
              + (f" ERROR {error}" if error else ""), flush=True)


if __name__ == "__main__":
    main()
