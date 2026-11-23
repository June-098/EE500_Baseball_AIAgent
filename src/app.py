"""Streamlit chat front end for the baseball hitting agent.

Run from the project folder, with the venv active::

    streamlit run src/app.py
"""

from __future__ import annotations

import streamlit as st

from agent import BaseballAgent, HitterProfile, remaining_issues

EQUIPMENT_CHOICES = [
    "bat", "batting tee", "hitting net", "baseball", "soft training ball",
    "tennis ball", "PVC pipe", "basketball", "BOSU ball", "mirror",
]
LEVELS = {"Not specified": None, "Youth": "youth", "High school": "high_school",
          "Adult amateur": "adult_amateur"}
HANDEDNESS = {"Not specified": None, "Right-handed": "right", "Left-handed": "left", "Switch": "switch"}
HISTORY_TURNS = 8  # earlier question/answer pairs sent back to the model

st.set_page_config(page_title="Hitting Coach", page_icon="⚾", layout="centered")


@st.cache_resource
def get_agent() -> BaseballAgent:
    return BaseballAgent()


def safe_markdown(text: str) -> str:
    return text.replace("$", r"\$")  # keep "$85 million" from turning into LaTeX


def render_sources(sources: list[dict]) -> None:
    if not sources:
        return
    with st.expander(f"Sources ({len(sources)})"):
        for s in sources:
            heading = f" › {s['heading']}" if s.get("heading") else ""
            where = f"`{s['file']}`"
            if s.get("lines"):
                where += f" · lines {s['lines'][0]}–{s['lines'][1]}"
            link = ""
            if s.get("url"):
                label = f"▶ Video at {s['video_time']}" if s.get("video_time") else "Link"
                link = f"  \n[{label}]({s['url']})"
            credit = f"  \nSource: {s['source_name']}" if s.get("source_name") else ""
            st.markdown(f"**[{s['n']}]** {safe_markdown(s['title'] + heading)}  \n{where}{credit}{link}")


def render_trace(trace: list[dict]) -> None:
    if not trace:
        return
    with st.expander("How this answer was found"):
        for entry in trace:
            if entry["type"] == "thought":
                st.markdown(f"💭 {safe_markdown(entry['text'])}")
            elif entry["type"] == "validation":
                codes = ", ".join(sorted({i["code"] for i in entry["issues"]}))
                st.markdown(f"✅ `validate_response` → **{entry['status']}**" + (f" ({codes})" if codes else ""))
            else:
                st.markdown(f"🔧 `{entry['name']}` → **{entry['status']}**")
                st.json(entry["arguments"], expanded=False)


def render_assistant(message: dict) -> None:
    st.markdown(safe_markdown(message["content"]))
    issues = message.get("issues") or []
    if issues:
        lines = "\n".join(f"- **{i['code']}** ({i['severity']}): {safe_markdown(i['detail'])}" for i in issues)
        st.warning("The answer checker flagged these points it could not fully verify:\n\n" + lines)
    render_sources(message.get("sources", []))
    render_trace(message.get("trace", []))


# ---------------------------------------------------------------- setup
try:
    agent = get_agent()
except Exception as exc:  # usually a missing API key
    st.error(f"The agent could not start: {exc}")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []   # what the page shows
    st.session_state.evidence = {}   # evidence IDs seen in this conversation

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Your profile")
    st.caption("Used for every answer in this conversation.")
    level = LEVELS[st.selectbox("Level", list(LEVELS))]
    handedness = HANDEDNESS[st.selectbox("Bats", list(HANDEDNESS))]
    goal = st.text_input("Goal", placeholder="e.g. more line drives, fewer strikeouts").strip() or None
    knows_equipment = st.checkbox("I know what equipment I have")
    equipment = (st.multiselect("Equipment available", EQUIPMENT_CHOICES, default=["bat"])
                 if knows_equipment else None)
    profile = HitterProfile(level=level, handedness=handedness, goal=goal, equipment=equipment)

    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.evidence = {}
        st.rerun()

    st.divider()
    st.subheader("Knowledge base")
    status = agent.index_status()
    if status["ok"]:
        st.caption(
            f"{status['child_count']} passages · {status['embedding_model']} "
            f"({status['dimensions']} dims)  \n"
            f"corpus {status['corpus_version'][:12]} · built {status['built_at'][:10]}"
        )
    else:
        st.error("Index needs a rebuild:\n\n" + "\n".join(f"- {r}" for r in status["reasons"]))

# ---------------------------------------------------------------- chat
st.title("⚾ Hitting Coach")
st.caption("Answers come from the team's hitting notes and the 2026 Baseball Savant export, "
           "with numbered sources.")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            render_assistant(message)
        else:
            st.markdown(safe_markdown(message["content"]))

question = st.chat_input("Ask about swing mechanics, drills, or MLB hitters")
if question:
    with st.chat_message("user"):
        st.markdown(safe_markdown(question))

    history = []
    for m in st.session_state.messages[-2 * HISTORY_TURNS:]:
        history.append({"role": m["role"], "content": m.get("raw", m["content"])})

    with st.chat_message("assistant"):
        with st.status("Thinking…", expanded=False) as progress:
            def on_step(entry: dict) -> None:
                if entry["type"] == "tool":
                    progress.write(f"🔧 {entry['name']} → {entry['status']}")
                elif entry["type"] == "validation":
                    progress.write(f"✅ checking the answer → {entry['status']}")
                else:
                    progress.write(f"💭 {entry['text']}")

            try:
                result = agent.run(question, history, profile, st.session_state.evidence, on_step)
            except Exception as exc:
                progress.update(label="Something went wrong", state="error")
                st.error(f"The request failed ({type(exc).__name__}). Please try again.")
                st.stop()
            tools_used = sum(1 for e in result.trace if e["type"] == "tool")
            progress.update(label=f"Done · {tools_used} tool call{'s' if tools_used != 1 else ''}",
                            state="complete")

        reply = {"role": "assistant", "content": result.answer, "raw": result.answer,
                 "sources": result.sources, "trace": result.trace,
                 "issues": remaining_issues(result.validation)}
        render_assistant(reply)

    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append(reply)
