"""Shared helpers for the evaluation harness.

* ``load_golden()``      -- the 50 questions in golden_set.jsonl, each paired with
                            a reference answer (golden_questions_english_qa_V2.md)
                            or an expected-behavior rubric (rubrics.json).
* ``UsageRecorder`` and ``CountingClient`` -- wrap an OpenAI client and record every
                            chat / embedding call (model, tokens, wall time) so
                            token counts come straight from the API's ``usage``.
* ``summarize()``        -- accuracy, avg turns, mean / p95 latency, avg tokens.
"""

from __future__ import annotations

import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

EVAL_DIR = Path(__file__).resolve().parent
PROJECT_DIR = EVAL_DIR.parent
SRC_DIR = PROJECT_DIR / "src"
RESULTS_DIR = EVAL_DIR / "results"
GOLDEN_PATH = EVAL_DIR / "golden_set.jsonl"
REFERENCE_PATH = PROJECT_DIR / "golden_questions_english_qa_V2.md"
RUBRICS_PATH = EVAL_DIR / "rubrics.json"
PASS_SCORE = 4     # holistic method: judge score 1-5; >= 4 counts as accurate
RECALL_PASS = 0.6  # recall method: key-point recall >= 0.6 and no contradiction

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def load_golden() -> list[dict]:
    """Return [{id, question, reference, reference_kind, reference_id}]."""
    md = REFERENCE_PATH.read_text(encoding="utf-8")
    refs: dict[str, tuple[str, str]] = {}
    for block in re.split(r"\n---+\n", md):
        m = re.search(r"^Q(\d+)\.\s*(.+?)\n+A\.\s*(.*)$", block.strip(), re.S | re.M)
        if m:
            refs[_norm(m.group(2))] = (f"V2-Q{m.group(1)}", m.group(3).strip())
    rubrics = json.loads(RUBRICS_PATH.read_text(encoding="utf-8"))

    items = []
    for line in GOLDEN_PATH.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*(\d+)\.\s*(.+)", line)
        if not m:
            continue
        qid, question = int(m.group(1)), m.group(2).strip()
        if str(qid) in rubrics:
            kind, ref_id, reference = "rubric", f"rubric-{qid}", rubrics[str(qid)]
        elif _norm(question) in refs:
            kind = "reference"
            ref_id, reference = refs[_norm(question)]
        else:
            raise SystemExit(f"Golden Q{qid} has no reference answer or rubric: {question}")
        items.append({"id": qid, "question": question, "reference": reference,
                      "reference_kind": kind, "reference_id": ref_id})
    return items


# ----------------------------------------------------------------------------
# Token / call accounting
# ----------------------------------------------------------------------------
@dataclass
class UsageRecorder:
    calls: list[dict] = field(default_factory=list)

    def reset(self) -> None:
        self.calls = []

    def add(self, kind: str, model: str, usage, seconds: float) -> None:
        details = getattr(usage, "completion_tokens_details", None)
        self.calls.append({
            "kind": kind,
            "model": model,
            "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
            "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
            "reasoning_tokens": getattr(details, "reasoning_tokens", 0) or 0,
            "seconds": round(seconds, 3),
        })

    def totals(self) -> dict:
        def total(kinds, key):
            return sum(c[key] for c in self.calls if c["kind"] in kinds)
        chat = ("agent_turn", "validator_judge", "baseline")
        return {
            "prompt_tokens": total(chat, "prompt_tokens"),
            "completion_tokens": total(chat, "completion_tokens"),
            "reasoning_tokens": total(chat, "reasoning_tokens"),
            "total_tokens": total(chat, "prompt_tokens") + total(chat, "completion_tokens"),
            "embedding_tokens": total(("embedding",), "prompt_tokens"),
            "llm_calls": sum(1 for c in self.calls if c["kind"] in chat),
            "model_turns": sum(1 for c in self.calls if c["kind"] in ("agent_turn", "baseline")),
        }


class _Completions:
    def __init__(self, inner, recorder: UsageRecorder):
        self._inner, self._recorder = inner, recorder

    def create(self, **kwargs):
        start = time.perf_counter()
        response = self._inner.create(**kwargs)
        # The agent's ReAct turns pass ``tools``; its internal claim checker
        # (BaseballAgent._judge) asks for a JSON object instead.
        kind = ("agent_turn" if "tools" in kwargs
                else "validator_judge" if "response_format" in kwargs else "baseline")
        self._recorder.add(kind, kwargs.get("model", "?"), response.usage, time.perf_counter() - start)
        return response


class _Chat:
    def __init__(self, inner, recorder):
        self.completions = _Completions(inner.completions, recorder)


class _Embeddings:
    def __init__(self, inner, recorder):
        self._inner, self._recorder = inner, recorder

    def create(self, **kwargs):
        start = time.perf_counter()
        response = self._inner.create(**kwargs)
        self._recorder.add("embedding", kwargs.get("model", "?"), response.usage, time.perf_counter() - start)
        return response


class CountingClient:
    """Drop-in wrapper for ``openai.OpenAI`` that records usage per call."""

    def __init__(self, inner, recorder: UsageRecorder):
        self._inner = inner
        self.chat = _Chat(inner.chat, recorder)
        self.embeddings = _Embeddings(inner.embeddings, recorder)

    def __getattr__(self, name):
        return getattr(self._inner, name)


# ----------------------------------------------------------------------------
# Aggregation
# ----------------------------------------------------------------------------
def run_suffix(run: int) -> str:
    """Run 1 keeps the original file names; later repeats get _run2, _run3, ..."""
    return "" if run == 1 else f"_run{run}"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def summarize(rows: list[dict]) -> dict:
    """Four headline metrics over scored rows (rows without a score are skipped for accuracy)."""
    lat = np.array([r["latency_s"] for r in rows])
    judged = [r["judge"] for r in rows if r.get("judge")]
    acc = {"accuracy_pct": None, "mean_score": None, "mean_recall": None,
           "recall_only_accuracy_pct": None, "with_contradiction": None}
    if judged and "recall" in judged[0]:  # key-point recall method
        recalls = [j["recall"] for j in judged]
        acc.update(
            accuracy_pct=round(100 * sum(j["passed"] for j in judged) / len(judged), 1),
            mean_recall=round(float(np.mean(recalls)), 3),
            recall_only_accuracy_pct=round(100 * sum(x >= RECALL_PASS for x in recalls) / len(recalls), 1),
            with_contradiction=sum(1 for j in judged if j["contradictions"]))
    elif judged:  # holistic 1-5 method
        scores = [j["score"] for j in judged]
        acc.update(accuracy_pct=round(100 * sum(s >= PASS_SCORE for s in scores) / len(scores), 1),
                   mean_score=round(float(np.mean(scores)), 2))
    return {
        "n": len(rows),
        **acc,
        "avg_turns": round(float(np.mean([r["turns"] for r in rows])), 2),
        "avg_tool_calls": round(float(np.mean([r.get("tool_calls", 0) for r in rows])), 2),
        "mean_latency_s": round(float(lat.mean()), 2),
        "p50_latency_s": round(float(np.percentile(lat, 50)), 2),
        "p95_latency_s": round(float(np.percentile(lat, 95)), 2),
        "avg_total_tokens": round(float(np.mean([r["usage"]["total_tokens"] for r in rows]))),
        "avg_prompt_tokens": round(float(np.mean([r["usage"]["prompt_tokens"] for r in rows]))),
        "avg_completion_tokens": round(float(np.mean([r["usage"]["completion_tokens"] for r in rows]))),
        "avg_embedding_tokens": round(float(np.mean([r["usage"]["embedding_tokens"] for r in rows]))),
        "errors": sum(1 for r in rows if r.get("error")),
    }
