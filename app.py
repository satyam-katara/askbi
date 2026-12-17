"""Streamlit UI for the BI Copilot.

Run:  streamlit run app.py
Without GEMINI_API_KEY it runs in the clearly-labelled offline fallback
(demo) mode; with the key set it uses the Gemini LLM path.
"""
import streamlit as st

from copilot.engine import ask
from copilot.fallback import UnsupportedQuestion

st.set_page_config(page_title="AskBI", layout="wide")
st.title("AskBI")
st.caption(
    "Ask a business question in plain English about the Olist e-commerce "
    "database (99,441 orders). The copilot writes SQL, validates that it is "
    "read-only, runs it, and shows the result."
)

EXAMPLES = [
    "What is the total revenue from delivered orders?",
    "What are the top 5 customer states by number of orders?",
    "Show monthly revenue from delivered orders in 2018.",
    "What percentage of delivered orders arrived on time?",
    "What are the top 10 product categories by items sold? Use English category names.",
]

question = st.text_input("Your question", placeholder=EXAMPLES[0])
st.write("Try:", " · ".join(f"`{e}`" for e in EXAMPLES))

if st.button("Ask") and question.strip():
    try:
        answer = ask(question.strip())
    except UnsupportedQuestion as exc:
        st.warning(str(exc))
    except Exception as exc:
        st.error(f"{type(exc).__name__}: {exc}")
    else:
        st.info(f"Mode: {answer['mode']}")
        st.subheader("Generated SQL")
        st.code(answer["sql"], language="sql")
        st.subheader("Result")
        st.dataframe(
            [dict(zip(answer["columns"], row)) for row in answer["rows"]],
            use_container_width=True,
        )
