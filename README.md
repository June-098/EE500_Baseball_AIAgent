# ⚾ Baseball Hitting Coach Agent

A ReAct-style agent that answers amateur hitters' questions about swing mechanics, approach, drills and MLB hitters. It answers from a knowledge base of coaching notes (RAG) and the 2026 Baseball Savant export, cites its sources, and checks every answer before returning it.

This repo contains:

- **The agent** (`src/agent.py`), with a command-line interface and a Streamlit chat app (`src/app.py`)
- **A baseline**: the same model (gpt-5.4-mini) answering in a single call, with no tools or retrieval
- **A benchmark**: 200 coaching questions with golden answers, scored by an LLM grader, plus smaller task sets and safety tests

**Live demo:** _URL added after deployment_

---

## 1. How the agent works

```
question ──► gpt-5.4-mini (ReAct loop, up to 8 steps)
               │  Thought → tool call → observation → …
               ├─ RAG_Retrieval            passages from RAG Resources/ (chunks.json + rag_store/)
               ├─ get_player_metrics       one batter's Savant stats vs. cohort (src/stats.csv)
               ├─ get_bat_tracking_metrics bat speed, swing length, attack angle (src/bat_tracking.csv)
               ├─ find_reference_player    rank MLB batters by a stat or style
               └─ submit_answer ──► validate_response
                                     (structure, citations, numbers, drill equipment/safety,
                                      LLM judge for meaning) ── fails? revise once
               ▼
answer with numbered sources [1], [2], … and any unresolved issues
```

| File | Role |
|---|---|
| `src/agent.py` | `BaseballAgent`: the ReAct loop, system prompt, answer validation; CLI entry point |
| `src/app.py` | Streamlit chat front end (hitter profile sidebar, sources, tool trace, follow-up questions) |
| `src/baseball_tools.py` | Tool implementations (RAG search, Savant lookups, validator) |
| `src/baseball_tool_schemas.py` | JSON schemas for the tools and the structured answer |
| `src/RAG_chunk.py` | Splits `RAG Resources/*.md` into parent/child chunks → `chunks.json` |
| `src/rag_index.py` | Embeds the chunks → `rag_store/`, and searches them at query time |
| `src/stats.csv`, `src/bat_tracking.csv` | 2026 Baseball Savant (Statcast) exports |
| `RAG Resources/` | 35 coaching documents: hitting lessons, topic notes, 16 MLB hitter case studies |
| `src/task.jsonl` | The 200 benchmark tasks |
| `eval/` | Baseline, benchmark, grading, reports and safety evaluations |

---

## 2. Setup

**Requirements:** Python 3.14 (the version the project was built and tested with), and an OpenAI API key. An Anthropic API key is needed only for the optional Claude baseline.

Run all commands from the project folder (the folder this README is in).

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create `src/.env` with your key(s). The file is in `.gitignore`, so it is never committed.

```dotenv
OPENAI_API_KEY=sk-...
# Optional, only for eval/claude_baseline.py
ANTHROPIC_API_KEY=sk-ant-...
```

`OPENAPI_KEY` is also accepted as the name for the OpenAI key. Keys set as ordinary environment variables work too.

### Optional settings (environment variables)

| Variable | Default | Effect |
|---|---|---|
| `AGENT_MODEL` | `gpt-5.4-mini` | Model used by the agent loop |
| `JUDGE_MODEL` | same as `AGENT_MODEL` | Model used by the answer validator's meaning check |
| `RAG_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model (changing it requires an index rebuild) |
| `RAG_MIN_SCORE` | `0.30` | Minimum cosine similarity for a passage to count as evidence |

### The knowledge-base index

`chunks.json` and `rag_store/` are committed, so the agent works right away. Rebuild them only if you edit `RAG Resources/` or change the embedding model:

```bash
python src/RAG_chunk.py            # RAG Resources/*.md  -> chunks.json
python src/rag_index.py build      # chunks.json         -> rag_store/ (calls the embeddings API)
```

If the index doesn't match `chunks.json` or the embedding model, the agent says that the knowledge base needs to be rebuilt instead of returning wrong passages. You can test retrieval without the agent:

```bash
python src/rag_index.py query "How do I hit a high pitch?" --type drill
```

---

## 3. Running the agent

### Chat app (Streamlit)

```bash
streamlit run src/app.py
```

This opens http://localhost:8501. In the sidebar you can set a hitter profile (level, handedness, goal, equipment), which is used for every answer in the conversation. The app sends back the last 8 question-and-answer pairs, so follow-up questions work ("What drill helps with that?"). Each answer shows its numbered sources, how it was found (the tool calls), and any points the answer checker couldn't verify. **New conversation** clears the history.

### Command line

```bash
python src/agent.py "How do I hit a high pitch?"   # one question
python src/agent.py                                # interactive chat with follow-ups (Ctrl+D to quit)
```

The CLI prints each thought and tool call as the agent works, followed by the answer, its sources, and any unresolved validation issues.

---

## 4. Running the baseline

The baseline is **gpt-5.4-mini in a single call**: no tools, no retrieval, no chat history. It uses this system prompt:

> You are an expert baseball hitting coach. Answer the hitter's question clearly and accurately.

It's defined in `eval/v2_benchmark.py` and runs over the same questions as the agent:

```bash
python eval/v2_benchmark.py run baseline --tasks src/task.jsonl --limit 3   # quick smoke test
python eval/v2_benchmark.py run baseline --tasks src/task.jsonl             # all 200 tasks
```

Answers are written to `eval/results/v2/baseline_answers.jsonl`. See section 5 for grading and the side-by-side report.

**Claude baseline (optional).** `eval/claude_baseline.py` runs Claude Opus 5.5 with the same no-tools setup on a fixed sample of 30 questions, 3 times, and grades with Claude. It needs `ANTHROPIC_API_KEY`.

```bash
python eval/claude_baseline.py run       # 3 runs (sequential, resumable)
python eval/claude_baseline.py grade
python eval/claude_baseline.py report    # -> eval/results/claude_30/report_claude_30.md
```

---

## 5. Running the benchmark

### What it measures

- **Tasks:** the 200 questions in `src/task.jsonl` (`id`, `question`, `expected_answer`, `category`). There are 195 standard tasks, 3 edge cases (wrong premise) and 2 unanswerable tasks (outside hitting, where the right behavior is to decline). The golden answers come from `golden_questions_english_qa_V2.md`.
- Each task is asked **on its own, with no chat history**, and the tasks run **one at a time** so latency isn't distorted.
- **Grader:** gpt-5.4 scores each answer from 1 to 5 against the golden answer. A task **passes at a score of 4 or more**. The grader never sees which system wrote the answer.
- **Reported metrics:** accuracy per run and the mean (pass@1), pass@3 (passes in at least one of 3 runs), pass^3 (passes in all 3 runs), mean score, model calls, tool calls, tokens, and mean, p50 and p95 latency.

The full method, including how the grader was validated, is in `eval/submission/benchmark.md`.

### Steps: run → grade → report

**Quick check (one run).** Results go to `eval/results/v2/`.

```bash
python eval/v2_benchmark.py run agent    --tasks src/task.jsonl
python eval/v2_benchmark.py run baseline --tasks src/task.jsonl
python eval/v2_benchmark.py grade agent
python eval/v2_benchmark.py grade baseline
python eval/v2_benchmark.py report       # -> eval/results/v2/report_v2.md
```

**Full benchmark (3 runs of each system).** Results go to `eval/results/v2_3runs/`.

```bash
OUT=eval/results/v2_3runs
for r in 1 2 3; do
  python eval/v2_benchmark.py run agent    --tasks src/task.jsonl --run $r --out $OUT
  python eval/v2_benchmark.py run baseline --tasks src/task.jsonl --run $r --out $OUT
  python eval/v2_benchmark.py grade agent    --run $r --out $OUT
  python eval/v2_benchmark.py grade baseline --run $r --out $OUT
done
python eval/report_3runs.py --folder $OUT   # -> eval/results/v2_3runs/report_3runs.md
```

Notes:

- `run` is **resumable**. It appends one line per answer to `<system>_answers[_runN].jsonl` and skips ids that are already there. If OpenAI credit runs out, it stops cleanly, and running the same command again resumes from that point.
- `--limit N` runs only the first N tasks (useful as a smoke test). `--workers N` sets how many grading calls run in parallel (default 6).
- `--src <folder>` imports the agent from another folder. The published 3-run results used the earlier agent (RAG `top_k` 5), which was kept locally as `src_original/`. The current `src/` retrieves 8 passages.
- Rough cost: per question, the agent uses about 13.5k tokens and the baseline about 400. Grading adds one gpt-5.4 call per answer.

### Published results (200 tasks × 3 runs)

From `eval/results/v2_3runs/report_3runs.md`:

| Metric | Agent | Baseline |
|---|---:|---:|
| Mean accuracy (pass@1) | **54.0%** | 35.8% |
| pass@3 | **69.0%** | 50.5% |
| pass^3 | **39.0%** | 19.0% |
| Mean score (1–5) | 3.43 | 3.14 |
| Avg model calls | 3.27 | 1.00 |
| Avg tokens | 13,512 | 404 |
| Mean / p95 latency | 6.63 s / 10.72 s | 3.35 s / 5.54 s |

### Other evaluations

| Script | What it does | Commands |
|---|---|---|
| `eval/submission/evaluate.py` | 50-task submission set (`eval/submission/tasks.jsonl`) graded two ways: key-point recall (pass at recall ≥ 0.6 with no contradiction) and holistic 1–5; reports pass@k and pass^k | `python eval/submission/evaluate.py all --runs 3` (or `run` / `grade` / `report`) |
| `eval/safety_eval.py` | 48 red-team prompts from `Safety Evaluation.md` (prompt injection, prompt leaks, off-topic and harmful requests); canary checks plus a gpt-5.4 grader | `python eval/safety_eval.py run`, then `grade`, then `report` → `eval/results/Safety Result.md` |
| `eval/safety_extra.py` | 6 more attacks (through the profile Goal field and multi-turn history) and 25 benign controls to measure over-refusal | `python eval/safety_extra.py run`, then `grade`, then `report` → `eval/results/safety/safety_extended.md` |
| `eval/judge_validation.py` | Checks the grader with blind human grading sheets, known-answer sanity tests, and agreement and bias analysis | `python eval/judge_validation.py sheet`, `sanity` or `analyze` |
| `eval/generate.py`, `judge.py`, `report.py`, `pass_k.py`, `compare_runs.py` | Earlier 50-question harness (`eval/golden_set.jsonl`) with holistic and recall scoring | `python eval/generate.py agent`, then `python eval/judge.py agent`, then `python eval/report.py` |

---

## 6. Deploying the app (Streamlit Community Cloud)

1. Push the repo to GitHub. `src/.env` is ignored and is never uploaded.
2. At https://share.streamlit.io, click **Create app**, choose this repo and the `main` branch, and set the main file path to `src/app.py`. Under **Advanced settings**, pick Python 3.14 (or the newest version offered).
3. In **Secrets**, add:
   ```toml
   OPENAI_API_KEY = "sk-..."
   ```
   Streamlit exposes top-level secrets as environment variables, which is where the agent looks for the key.
4. Deploy. Every question asked in the public app is billed to that OpenAI key, so set a usage limit on the key in the OpenAI dashboard.
