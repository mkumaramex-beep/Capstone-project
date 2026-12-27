"""Local-only Streamlit care console backed by the offline help-centre mock."""
import json
from pathlib import Path

import streamlit as st

from guards import guard
from mock_llm import FALLBACK, REFUSAL
from rag import answer_question, load_chunks


ROOT = Path(__file__).resolve().parent


@st.cache_resource
def chunk_store():
    return load_chunks("article")


def main():
    st.title("Airtel Care Assistant")
    question = st.text_input("Ask the care desk", key="question")
    clicked = st.button("Ask", key="ask")
    if "history" not in st.session_state:
        st.session_state.history = []

    if clicked:
        decision = guard(question)
        if decision != "allow":
            outcome = "Blocked: " + decision
            st.warning(outcome)
        else:
            with (ROOT / "outputs/rag_choice.json").open(encoding="utf-8") as stream:
                choice = json.load(stream)
            answer = answer_question(
                question,
                chunk_store(),
                choice["k"],
                choice["threshold"],
            )
            if answer in (FALLBACK, REFUSAL):
                outcome = answer
                st.error(answer)
            else:
                outcome = answer
                st.success(answer)
        st.session_state.history.append({"question": question, "outcome": outcome})

    st.sidebar.markdown("## Recent questions")
    for item in reversed(st.session_state.history):
        st.sidebar.markdown(f"**Q:** {item['question']}\n\n**Result:** {item['outcome']}")
        st.sidebar.divider()


main()
