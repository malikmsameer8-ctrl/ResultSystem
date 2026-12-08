"""
app.py  -  SOFTWARE KI SCREEN (WEBSITE)
---------------------------------------
Chalane ka tareeqa:  python -m streamlit run app.py
"""
import time

import pandas as pd
import streamlit as st

from processor import DEFAULT_PASS_MARK, process_all, summarise

st.set_page_config(page_title="Exam Result Processor", page_icon="🎓", layout="wide")

SAMPLE_CSV = """name,maths,english,science
Asha,78,85,91
Ben,45,38,52
Chen,92,88,95
Dara,abc,70,66
Eli,60,105,58
Fay,55,62,49
"""


def read_upload(uploaded):
    """CSV ya Excel file parh kar table banata hai."""
    if uploaded.name.lower().endswith(".xlsx"):
        df = pd.read_excel(uploaded, dtype=str)
    else:
        df = pd.read_csv(uploaded, dtype=str, encoding="utf-8-sig")
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df.fillna("")


# ----------------------------- Sidebar -----------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    pass_mark = st.slider("Pass marks (har subject mein)", 0, 100, DEFAULT_PASS_MARK)
    st.download_button("📄 Sample marks.csv download karein", SAMPLE_CSV,
                       file_name="marks.csv", mime="text/csv")
    st.caption("Pehle column ka naam `name` hona chahiye. Baqi columns subjects hain.")

# ----------------------------- Header ------------------------------
st.title("🎓 Examination Result Processing System")
st.caption("Marks upload karein. Software check karega, grade lagayega aur class summary banayega.")

uploaded = st.file_uploader("Marks file upload karein (CSV ya Excel)", type=["csv", "xlsx"])
if uploaded is None:
    st.info("👆 File upload karein. File nahi hai to sidebar se sample download karein.")
    st.stop()

try:
    df = read_upload(uploaded)
except Exception as e:
    st.error(f"File parhne mein masla aya: {e}")
    st.stop()

if "name" not in df.columns or len(df.columns) < 2:
    st.error("File mein `name` column aur kam az kam aik subject column hona chahiye.")
    st.stop()

subjects = [c for c in df.columns if c != "name"]

start = time.perf_counter()
results, errors = process_all(df.to_dict("records"), subjects, pass_mark)
elapsed = time.perf_counter() - start

if not results:
    st.error("Koi theek record nahi mila.")
    st.write(errors)
    st.stop()

summary = summarise(results, subjects)

# ----------------------------- Metrics -----------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total students", summary["students"])
c2.metric("Class average", summary["class_average"])
c3.metric("Pass rate", f"{summary['pass_rate']}%")
c4.metric("Ghalatiyan", len(errors))
st.caption(f"⏱️ {len(df)} rows {elapsed:.3f} seconds mein process hui.")

tab_results, tab_analysis, tab_errors = st.tabs(["📋 Results", "📊 Class Analysis", "⚠️ Ghalatiyan"])

# ----------------------------- Results -----------------------------
with tab_results:
    results_df = pd.DataFrame(results)
    cols = ["rank"] + [c for c in results_df.columns if c != "rank"]
    results_df = results_df[cols]

    f1, f2 = st.columns([2, 1])
    search = f1.text_input("🔍 Student ka naam dhoondein")
    status_filter = f2.selectbox("Status", ["All", "PASS", "FAIL"])

    view = results_df
    if search:
        view = view[view["name"].str.contains(search, case=False)]
    if status_filter != "All":
        view = view[view["status"] == status_filter]

    st.dataframe(view, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Graded results download (CSV)",
                       results_df.to_csv(index=False).encode("utf-8"),
                       file_name="graded_results.csv", mime="text/csv")

# ----------------------------- Analysis ----------------------------
with tab_analysis:
    left, right = st.columns(2)
    with left:
        st.subheader("Grade distribution")
        st.bar_chart(pd.Series(summary["grade_counts"], name="students"))
    with right:
        st.subheader("Subject averages")
        st.bar_chart(pd.Series(summary["subject_averages"], name="average"))

    top, low = summary["top"], summary["lowest"]
    st.success(f"🏆 Top student: **{top['name']}** ({top['average']})")
    st.warning(f"📉 Lowest average: **{low['name']}** ({low['average']})")

# ----------------------------- Errors ------------------------------
with tab_errors:
    if errors:
        st.write("Yeh records skip hue. File theek karke dobara upload karein:")
        st.dataframe(pd.DataFrame({"Ghalti": errors}), use_container_width=True, hide_index=True)
    else:
        st.success("Koi ghalti nahi mili ✅")
