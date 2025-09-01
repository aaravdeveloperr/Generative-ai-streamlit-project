
import streamlit as st
from src.parser import classify_problem, ParsedProblem
from src.solvers import solve_problem, SolutionResult
from src.explainers import generate_alternative_explanations
from src.utils import load_examples, style_note
from datetime import datetime
from pathlib import Path

st.set_page_config(page_title="AltMath: AI-Style Alternative Explanations", page_icon="🧠", layout="wide")

st.title("🧠 AltMath — Alternative Explanations for Math Problems")
st.caption("A Streamlit app that generates multiple **styles** of explanations for a given math problem — procedural, intuitive, visual description, equation-first, unit-rate, and verification-based.")
st.markdown(style_note("Tip: Start with a short problem statement like 'Solve 2x + 6 = 20' or 'What is 15% of 80?'.", kind="info"), unsafe_allow_html=True)

# Sidebar controls
with st.sidebar:
    st.header("⚙️ Controls")
    level = st.selectbox("Target level", ["Elementary", "Middle School", "High School", "College"])
    verbosity = st.select_slider("Verbosity", options=["short", "medium", "detailed"], value="medium")
    n_alts = st.slider("Number of alternative explanations", min_value=2, max_value=6, value=4)
    tone = st.selectbox("Tone", ["friendly", "neutral", "academic"])
    include_check = st.checkbox("Include a verification / check step", value=True)
    show_steps = st.checkbox("Show symbolic steps (LaTeX where applicable)", value=True)
    examples = load_examples()
    st.divider()
    chosen_example = st.selectbox("Try an example", ["(none)"] + [e["title"] for e in examples])
    if chosen_example != "(none)":
        example_text = next(e for e in examples if e["title"] == chosen_example)["problem"]
    else:
        example_text = ""

tabs = st.tabs(["Explain", "About", "Export"])

with tabs[0]:
    problem_text = st.text_area("Paste your math problem:", value=example_text, height=140, placeholder="e.g., Solve 3x - 5 = 16, or What is 12% of 250?")
    run = st.button("Generate Explanations 🚀", type="primary", use_container_width=True)
    if run and problem_text.strip():
        parsed: ParsedProblem = classify_problem(problem_text)
        sol: SolutionResult = solve_problem(parsed)

        col1, col2 = st.columns([1,1])
        with col1:
            st.subheader("🧩 Problem Understanding")
            st.write(f"**Detected type:** `{parsed.kind}`")
            st.write(f"**Canonical form:** {parsed.canonical or '—'}")
        with col2:
            st.subheader("✅ Final Answer")
            if isinstance(sol.answer, (list, tuple, set)):
                st.write(", ".join(str(x) for x in sol.answer))
            else:
                st.write(str(sol.answer))
            if sol.answer_latex:
                st.latex(sol.answer_latex)
            if sol.notes:
                st.markdown(style_note(sol.notes, kind="note"), unsafe_allow_html=True)

        if sol.steps_latex and show_steps:
            st.subheader("🧮 Symbolic Steps")
            for step in sol.steps_latex:
                st.latex(step)

        st.subheader("🧠 Alternative Explanations")
        alts = generate_alternative_explanations(
            parsed=parsed,
            solution=sol,
            level=level,
            verbosity=verbosity,
            tone=tone,
            include_check=include_check,
            n_alts=n_alts
        )
        for i, alt in enumerate(alts, 1):
            with st.expander(f"Explanation {i}: {alt['label']}"):
                st.markdown(alt["text"])

        st.session_state["last_export"] = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "problem": problem_text,
            "detected_type": parsed.kind,
            "canonical": parsed.canonical,
            "answer": sol.answer if not hasattr(sol.answer, "__iter__") or isinstance(sol.answer, str) else list(sol.answer),
            "explanations": alts,
            "steps_latex": sol.steps_latex,
            "answer_latex": sol.answer_latex,
            "notes": sol.notes
        }

with tabs[1]:
    st.markdown("""
### What is this?
**AltMath** generates *multiple, distinct* explanations for a single math problem.  
It uses rule-based heuristics and symbolic math (via `sympy`) to compute answers and then writes explanations in different styles.

### Supported problem types
- Arithmetic expressions (order of operations)  
- Linear equations in one variable (e.g., `2x + 6 = 20`)  
- Simple percentages (e.g., `15% of 80`, increase/decrease by %)  
- Ratios & proportions (e.g., `3:5 = x:20`)  
- Averages (mean) of numbers

It will still try to give a general, high-level plan for other problems.

### Local-first & private
All computation happens in your browser session with a local Python backend — no external APIs.

### Tech
- Python 3.10+
- Streamlit
- SymPy
""")

with tabs[2]:
    st.subheader("Export your run")
    st.write("After you generate explanations, you can export them as a Markdown file.")
    if st.button("Create Markdown file", use_container_width=True):
        export = st.session_state.get("last_export")
        if not export:
            st.warning("Run an explanation first.")
        else:
            md_lines = []
            md_lines.append(f"# AltMath Export — {export['timestamp']}")
            md_lines.append("")
            md_lines.append("## Problem")
            md_lines.append(export["problem"])
            md_lines.append("")
            md_lines.append("## Detected Type")
            md_lines.append(f"`{export['detected_type']}`  ")
            md_lines.append("")
            md_lines.append("## Canonical Form")
            md_lines.append(str(export["canonical"]))
            md_lines.append("")
            md_lines.append("## Final Answer")
            md_lines.append(str(export["answer"]))
            if export.get("answer_latex"):
                md_lines.append("")
                md_lines.append("**LaTeX:**")
                md_lines.append(f"$$ {export['answer_latex']} $$")
            md_lines.append("")
            if export.get("steps_latex"):
                md_lines.append("## Symbolic Steps")
                for s in export["steps_latex"]:
                    md_lines.append(f"$$ {s} $$")
            md_lines.append("")
            md_lines.append("## Alternative Explanations")
            for i, alt in enumerate(export["explanations"], 1):
                md_lines.append(f"### {i}. {alt['label']}")
                md_lines.append(alt["text"])
                md_lines.append("")
            md_text = "\n".join(md_lines)
            out = Path("altmath_export.md")
            out.write_text(md_text, encoding="utf-8")
            st.success("Markdown file created. Use the link below to download.")
            st.download_button("Download altmath_export.md", data=md_text, file_name="altmath_export.md", mime="text/markdown", use_container_width=True)
