import time

import streamlit as st

from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Hermione",
    page_icon="📑",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── CSS ──────────────────────────────────────────────────────────────────────
# Direction: "Marginalia / Reviewer's Desk"
# Newsreader for the page and the report, Hanken Grotesk for UI.
# Blue is for the primary action and focus only. Red is for reviewer notes only.
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,600&family=Hanken+Grotesk:wght@400;500;600&display=swap');

:root {
  --bg:      #F4F6F7;
  --surface: #FFFFFF;
  --ink:     #14181F;
  --muted:   #566170;
  --accent:  #0F5C8C;
  --accent-hover: #0B4A72;
  --mark:    #B3261E;
  --border:  #D7DCE1;
}

html, body, .stApp, [class*="css"] {
  font-family: 'Hanken Grotesk', sans-serif;
  color: var(--ink);
}
.stApp { background: var(--bg); }

/* hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { max-width: 1100px; padding: 3rem 2rem 5rem; }

/* masthead + prompt */
.masthead {
  font-family: 'Newsreader', serif;
  font-weight: 600;
  font-size: 1.2rem;
  margin-bottom: 3.5rem;
}
.prompt {
  font-family: 'Newsreader', serif;
  font-weight: 400;
  font-size: clamp(2.2rem, 4.5vw, 3.4rem);
  line-height: 1.08;
  letter-spacing: -0.01em;
  max-width: 16ch;
  margin: 0 0 0.75rem;
  padding: 0;
}
.hint {
  color: var(--muted);
  font-size: 1rem;
  margin: 0 0 2rem;
  max-width: 48ch;
}

/* input */
.stTextInput input {
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: 6px !important;
  color: var(--ink) !important;
  font-size: 1.05rem !important;
  padding: 0.8rem 1rem !important;
}
.stTextInput input::placeholder { color: var(--muted) !important; opacity: 1 !important; }
.stTextInput input:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 2px var(--accent) !important;
}
.stTextInput label p {
  font-size: 0.875rem !important;
  font-weight: 500 !important;
  color: var(--ink) !important;
}

/* buttons: flat, colour-only hover */
.stButton > button, .stDownloadButton > button {
  border-radius: 6px !important;
  font-weight: 600 !important;
  transition: background-color 0.12s, border-color 0.12s !important;
}
.stButton > button[data-testid="stBaseButton-primary"] {
  background: var(--accent) !important;
  color: #fff !important;
  border: 0 !important;
}
.stButton > button[data-testid="stBaseButton-primary"]:hover {
  background: var(--accent-hover) !important;
}
.stButton > button[data-testid="stBaseButton-secondary"],
.stDownloadButton > button {
  background: transparent !important;
  color: var(--ink) !important;
  border: 1px solid var(--border) !important;
  font-weight: 500 !important;
}
.stButton > button[data-testid="stBaseButton-secondary"]:hover,
.stDownloadButton > button:hover {
  border-color: var(--ink) !important;
}

/* signature: typeset report + margin notes */
.st-key-report p, .st-key-report li {
  font-family: 'Newsreader', serif;
  font-size: 1.125rem;
  line-height: 1.7;
  max-width: 68ch;
}
.st-key-report h1, .st-key-report h2, .st-key-report h3 {
  font-family: 'Newsreader', serif;
  font-weight: 600;
  letter-spacing: -0.005em;
}
.st-key-critic {
  border-left: 2px solid var(--mark);
  padding-left: 1.25rem;
  font-size: 0.92rem;
  line-height: 1.6;
}
.notes-title {
  color: var(--mark);
  font-weight: 600;
  font-size: 0.875rem;
  margin: 0 0 0.5rem;
}

/* expander + status: quiet */
details summary p { color: var(--muted) !important; font-size: 0.9rem !important; }
</style>
""",
    unsafe_allow_html=True,
)

# ── Session state ────────────────────────────────────────────────────────────
st.session_state.setdefault("results", {})
st.session_state.setdefault("running", False)
st.session_state.setdefault("topic_input", "")


def use_example(text: str) -> None:
    st.session_state.topic_input = text


# ── Masthead + prompt ────────────────────────────────────────────────────────
st.markdown('<div class="masthead">Hermione</div>', unsafe_allow_html=True)
st.markdown(
    '<h1 class="prompt">What are you researching?</h1>'
    '<p class="hint">Get a sourced draft report and a reviewer\'s critique of it.</p>',
    unsafe_allow_html=True,
)

topic = st.text_input(
    "Topic",
    placeholder="e.g. CRISPR off-target effects, 2023–2025",
    key="topic_input",
)

examples = ["LLM agents 2025", "CRISPR gene editing", "Fusion energy progress"]
c_run, *c_ex = st.columns([2, 2, 2, 2])
run_btn = c_run.button("Run research", type="primary", use_container_width=True)
for col, ex in zip(c_ex, examples):
    col.button(
        ex,
        key=f"ex_{ex}",
        on_click=use_example,
        args=(ex,),
        use_container_width=True,
    )

# ── Trigger run ──────────────────────────────────────────────────────────────
if run_btn:
    if not topic.strip():
        st.warning("Enter a topic first.")
    else:
        st.session_state.results = {}
        st.session_state.running = True
        st.rerun()

# ── Pipeline (live status instead of static step cards) ──────────────────────
if st.session_state.running:
    results = {}
    topic_val = st.session_state.topic_input

    try:
        with st.status("Searching the web…", expanded=True) as status:
            results["search"] = build_search_agent().invoke(
                {
                    "messages": [
                        ("user", f"Find recent, reliable and detailed information about: {topic_val}")
                    ]
                }
            )["messages"][-1].content

            status.update(label="Reading the best source…")
            results["reader"] = build_reader_agent().invoke(
                {
                    "messages": [
                        (
                            "user",
                            f"Based on these search results about '{topic_val}', "
                            f"pick the most relevant URL and scrape it for deeper content.\n\n"
                            f"{results['search'][:800]}",
                        )
                    ]
                }
            )["messages"][-1].content

            status.update(label="Drafting report…")
            results["writer"] = writer_chain.invoke(
                {
                    "topic": topic_val,
                    "research": (
                        f"SEARCH RESULTS:\n{results['search']}\n\n"
                        f"DETAILED SCRAPED CONTENT:\n{results['reader']}"
                    ),
                }
            )

            status.update(label="Reviewing draft…")
            results["critic"] = critic_chain.invoke({"report": results["writer"]})

            status.update(label="Done", state="complete", expanded=False)

        st.session_state.results = results
    except Exception as exc:
        # keep whatever finished so the user doesn't lose partial work
        st.session_state.results = results
        st.error(f"The pipeline stopped: {exc}")
    finally:
        st.session_state.running = False

    if "writer" in st.session_state.results:
        st.rerun()

# ── Results: report + margin notes ───────────────────────────────────────────
r = st.session_state.results

if "writer" in r:
    st.divider()
    col_report, col_notes = st.columns([7, 3], gap="large")

    with col_report:
        with st.container(key="report"):
            st.markdown(r["writer"])
        st.download_button(
            "Download .md",
            r["writer"],
            file_name=f"research_report_{int(time.time())}.md",
            mime="text/markdown",
        )
        with st.expander("Sources and raw agent output"):
            st.markdown(r.get("search", ""))
            st.markdown(r.get("reader", ""))

    with col_notes:
        st.markdown('<p class="notes-title">Reviewer notes</p>', unsafe_allow_html=True)
        with st.container(key="critic"):
            st.markdown(r.get("critic", ""))