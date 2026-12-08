"""
Software ke har hisse ko test karta hai (backend, file types, zabanein, graphs, report).
Chalane ka tareeqa:  python test_processor.py
"""
import os
import tempfile

import charts
import exporter
import report_tables as rt
from file_loader import FileLoadError, read_table
from i18n import LANGUAGES, TEXT, error_message
from processor import analyse, clean_num, get_grade, load_dataset, validate_mark

HERE = os.path.dirname(os.path.abspath(__file__))
LONG_HEADER = ["Class", "Roll No", "Student Name", "Subject", "Professor", "Marks"]


# ---------------------------- grades aur validation ----------------------------
def test_grades():
    assert get_grade(95) == "A"
    assert get_grade(80) == "A"       # boundary
    assert get_grade(79.9) == "B"
    assert get_grade(40) == "E"
    assert get_grade(39.9) == "F"


def test_validation():
    assert validate_mark("75") == (75.0, None)
    assert validate_mark(" 62.5 ") == (62.5, None)
    assert validate_mark("abc") == (None, "not_number")
    assert validate_mark("105") == (None, "range")
    assert validate_mark("-1") == (None, "range")
    assert validate_mark("") == (None, "empty")
    assert validate_mark(None) == (None, "empty")
    assert validate_mark("nan") == (None, "range")


def test_clean_num():
    assert clean_num(78.0) == 78 and clean_num(78.456) == 78.5


# ---------------------------- data load ----------------------------
def long_table(rows):
    return [LONG_HEADER] + rows


def test_long_format_and_errors():
    table = long_table([
        ["A", "1", "Ali", "Maths", "Dr X", "80"],
        ["A", "1", "Ali", "English", "Dr Y", "70"],
        ["A", "2", "Sara", "Maths", "Dr X", "abc"],      # ghalat -> Sara skip
        ["A", "2", "Sara", "English", "Dr Y", "60"],
        ["A", "3", "Omar", "Maths", "Dr X", "105"],      # range
        ["A", "4", "Hina", "Maths", "Dr X", ""],         # empty
        ["A", "5", "Zed", "Maths", "Dr X", "50"],
        ["A", "5", "Zed", "Maths", "Dr X", "55"],        # duplicate
        ["A", "6", "", "Maths", "Dr X", "50"],           # naam khali (roll se naam)
        ["A", "", "", "Maths", "Dr X", "50"],            # naam aur roll dono khali
    ])
    ds = load_dataset(table)
    codes = sorted(e["code"] for e in ds["errors"])
    assert codes == sorted(["not_number", "range", "empty", "duplicate", "no_name"]), codes
    assert {e["name"] for e in ds["entries"]} == {"Ali", "6"}   # sirf theek students
    assert ds["format"] == "long"


def test_wide_format():
    table = [["name", "maths", "english", "class"],
             ["Ali", "80", "70", "X"], ["Sara", "50", "60", "Y"]]
    ds = load_dataset(table)
    assert ds["format"] == "wide" and ds["subjects"] == ["english", "maths"]
    assert ds["classes"] == ["X", "Y"]
    assert load_dataset([["name", "maths"], ["Ali", "80"]])["classes"] == ["General"]


def test_fatal_cases():
    assert load_dataset([])["fatal"] == "empty"
    assert load_dataset([["x", "y"], ["1", "2"]])["fatal"] == "no_columns"
    assert load_dataset([["name"], ["Ali"]])["fatal"] == "no_columns"


# ---------------------------- hisab ----------------------------
def sample_dataset():
    return load_dataset(long_table([
        ["A", "1", "Ali", "Maths", "Dr X", "90"], ["A", "1", "Ali", "English", "Dr Y", "80"],
        ["A", "2", "Sara", "Maths", "Dr X", "35"], ["A", "2", "Sara", "English", "Dr Y", "90"],
        ["B", "1", "Omar", "Maths", "Dr Z", "60"], ["B", "1", "Omar", "English", "Dr Y", "60"],
        ["B", "2", "Hina", "Maths", "Dr Z", "60"], ["B", "2", "Hina", "English", "Dr Y", "60"],
    ]))


def test_student_results_and_status():
    a = analyse(sample_dataset(), 40)
    by_name = {s["name"]: s for s in a["students"]}
    assert by_name["Sara"]["status"] == "FAIL" and by_name["Sara"]["failed"] == ["Maths"]
    assert by_name["Ali"]["average"] == 85 and by_name["Ali"]["grade"] == "A"
    # pass marks badlo to Sara ka status aur Omar ka status badlta hai
    assert analyse(sample_dataset(), 65)["summary"]["fail"] == 3


def test_rank_within_class_with_ties():
    a = analyse(sample_dataset(), 40)
    ranks = {s["name"]: s["rank"] for s in a["students"]}
    assert ranks["Ali"] == 1 and ranks["Sara"] == 2          # A mein
    assert ranks["Omar"] == 1 and ranks["Hina"] == 1          # B mein barabar


def test_class_subject_professor_stats():
    a = analyse(sample_dataset(), 40)
    classes = {c["class"]: c for c in a["classes"]}
    assert classes["A"]["students"] == 2 and classes["A"]["pass_rate"] == 50
    subjects = {s["subject"]: s for s in a["subjects"]}
    assert subjects["Maths"]["professors"] == "Dr X, Dr Z"
    assert subjects["Maths"]["highest"] == 90 and subjects["Maths"]["lowest"] == 35
    profs = {p["professor"]: p for p in a["professors"]}
    assert profs["Dr Y"]["students"] == 4 and profs["Dr Y"]["classes"] == "A, B"
    assert profs["Dr X"]["pass_rate"] == 50


def test_class_filter():
    a = analyse(sample_dataset(), 40, "B")
    assert {s["class"] for s in a["students"]} == {"B"}
    assert [p["professor"] for p in a["professors"]] == ["Dr Y", "Dr Z"]
    assert analyse(sample_dataset(), 40, "NOPE")["summary"] is None


# ---------------------------- alag alag file types ----------------------------
def check_sample(table, expected_students):
    ds = load_dataset(table)
    assert ds["format"] == "long" and not ds["errors"]
    assert analyse(ds, 40)["summary"]["students"] == expected_students


def test_read_excel_sample():
    ds = load_dataset(read_table(os.path.join(HERE, "Sample_Exam_Data.xlsx")))
    a = analyse(ds, 40)
    assert len(ds["classes"]) == 6 and len(ds["errors"]) == 3
    assert a["summary"]["students"] == 63 and len(a["professors"]) == 11


def test_read_word_and_pdf_samples():
    check_sample(read_table(os.path.join(HERE, "Sample_Word_BSCS-1B.docx")), 10)
    check_sample(read_table(os.path.join(HERE, "Sample_PDF_BSCS-1B.pdf")), 10)


def test_read_csv_variants():
    with tempfile.TemporaryDirectory() as d:
        for name, content, enc in (("a.csv", "name,maths\nAli,80\n", "utf-8"),
                                   ("b.csv", "name;maths\nAli;80\n", "utf-8-sig"),
                                   ("c.csv", "name,maths\nAli,80\n", "cp1252")):
            path = os.path.join(d, name)
            open(path, "w", encoding=enc, newline="").write(content)
            assert read_table(path) == [["name", "maths"], ["Ali", "80"]], name


def test_bad_files():
    with tempfile.TemporaryDirectory() as d:
        bad = os.path.join(d, "x.json"); open(bad, "w").write("{}")
        for path, code in ((bad, "unsupported"), (os.path.join(d, "none.csv"), "read_failed")):
            try:
                read_table(path)
                assert False, "error aana chahiye tha"
            except FileLoadError as e:
                assert e.code == code, e.code
        empty = os.path.join(d, "e.csv"); open(empty, "w").write("")
        try:
            read_table(empty); assert False
        except FileLoadError as e:
            assert e.code == "empty"


# ---------------------------- zabanein ----------------------------
def test_all_languages_complete():
    english = set(TEXT["en"])
    for code, _ in LANGUAGES:
        assert set(TEXT[code]) == english, code
    err = {"code": "range", "row": 5, "student": "Ali", "subject": "Maths", "value": "105"}
    assert "105" in error_message("en", err) and "105" in error_message("ur", err)
    for code in ("range", "empty", "not_number", "no_name", "no_subject", "duplicate"):
        e = {"code": code, "row": 2, "student": "S", "subject": "M", "value": "v"}
        for lang, _ in LANGUAGES:
            assert error_message(lang, e) != "err_" + code


# ---------------------------- tables, graphs, report ----------------------------
class FakeCanvas:
    def __init__(self): self.calls = 0
    def delete(self, *a): pass
    def __getattr__(self, name):
        if name.startswith("create_"):
            def draw(*a, **k): self.calls += 1
            return draw
        raise AttributeError(name)


def test_graphs_draw_without_errors():
    c = FakeCanvas()
    for w, h in ((900, 400), (500, 250), (100, 80)):
        charts.draw_bars(c, w, h, "t", ["Programming Fundamentals", "Calculus"], [73.5, 0], max_value=100)
        charts.draw_bars(c, w, h, "t", [], [])
        charts.draw_stacked(c, w, h, "t", ["A", "B"], [("Pass", [10, 3], "#0f0"), ("Fail", [2, 0], "#f00")])
        charts.draw_donut(c, w, h, "t", [("Pass", 51, "#0f0"), ("Fail", 12, "#f00")], "81%")
        charts.draw_donut(c, w, h, "t", [("Pass", 5, "#0f0"), ("Fail", 0, "#f00")])
        charts.draw_donut(c, w, h, "t", [("Pass", 0, "#0f0")])
    assert c.calls > 100
    assert charts._nice_ceiling(73) == 80 and charts._nice_ceiling(11) == 12


def test_tables_and_report_export():
    ds = load_dataset(read_table(os.path.join(HERE, "Sample_Exam_Data.xlsx")))
    a = analyse(ds, 40)
    for lang, _ in LANGUAGES:
        h, r, flags = rt.results_table(lang, a)
        assert len(r) == 63 and sum(flags) == a["summary"]["fail"]
    h, r, _ = rt.results_table("en", analyse(ds, 40, "BSCS-1A"), "BSCS-1A")
    assert "Calculus" in h                                   # subject columns aate hain
    assert len(rt.results_table("en", a, search="khan")[1]) > 0
    with tempfile.TemporaryDirectory() as d:
        sheets = rt.export_sheets("ur", a, ds)
        exporter.save_tables(os.path.join(d, "r.xlsx"), sheets)
        exporter.save_tables(os.path.join(d, "r.csv"), sheets)
        from openpyxl import load_workbook
        wb = load_workbook(os.path.join(d, "r.xlsx"))
        assert wb.sheetnames == ["Results", "Classes", "Subjects", "Professors", "Errors"]
        assert wb["Results"].max_row == 64 and wb["Errors"].max_row == 4


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS:", name)
    print("\nSab tests pass!")
