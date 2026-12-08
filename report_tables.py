"""
report_tables.py  -  TABLES TAYYAR KARNE WALA HISSA
===================================================
analysis (backend ka hisab) ko headers + rows mein badalta hai, chosen zaban mein.
Yahi tables screen par bhi dikhte hain aur Excel/CSV report mein bhi jate hain.
Is mein Tkinter nahi hai, is liye test karna aasan hai.
"""
from i18n import error_message, tr


def status_text(lang, status):
    return tr(lang, "st_pass" if status == "PASS" else "st_fail")


def results_table(lang, analysis, class_filter=None, search="", status_idx=0):
    """Wapas deta hai (headers, rows, fail_flags).
    status_idx: 0 = sab, 1 = sirf pass, 2 = sirf fail."""
    students = analysis["students"]
    if search:
        students = [s for s in students if search.lower() in s["name"].lower()
                    or search.lower() in s["roll"].lower()]
    if status_idx == 1:
        students = [s for s in students if s["status"] == "PASS"]
    elif status_idx == 2:
        students = [s for s in students if s["status"] == "FAIL"]

    # jab aik hi class chuni ho to har subject ka apna column dikhao
    subjects = sorted({sub for s in analysis["students"] for sub in s["marks"]}) if class_filter else []

    headers = [tr(lang, k) for k in ("col_rank", "col_class", "col_roll", "col_name")]
    headers += subjects
    headers += [tr(lang, k) for k in ("col_total", "col_average", "col_grade",
                                      "col_status", "col_failed_in")]
    rows, flags = [], []
    for s in students:
        row = [s["rank"], s["class"], s["roll"], s["name"]]
        row += [_num(s["marks"].get(sub)) for sub in subjects]
        row += [s["total"], s["average"], s["grade"], status_text(lang, s["status"]),
                ", ".join(s["failed"])]
        rows.append(row)
        flags.append(s["status"] == "FAIL")
    return headers, rows, flags


def _num(mark):
    from processor import clean_num
    return "" if mark is None else clean_num(mark)


def classes_table(lang, analysis):
    headers = [tr(lang, k) for k in ("col_class", "col_students", "col_average", "col_highest",
                                     "col_lowest", "col_pass", "col_fail", "col_pass_rate",
                                     "col_top_student")]
    rows = [[c["class"], c["students"], c["average"], c["highest"], c["lowest"],
             c["pass"], c["fail"], c["pass_rate"], c["top_student"]] for c in analysis["classes"]]
    return headers, rows


def subjects_table(lang, analysis):
    headers = [tr(lang, k) for k in ("col_subject", "col_professors", "col_classes",
                                     "col_students", "col_average", "col_highest", "col_lowest",
                                     "col_pass", "col_fail", "col_pass_rate")]
    rows = [[s["subject"], s["professors"], s["classes"], s["students"], s["average"],
             s["highest"], s["lowest"], s["pass"], s["fail"], s["pass_rate"]]
            for s in analysis["subjects"]]
    return headers, rows


def professors_table(lang, analysis):
    headers = [tr(lang, k) for k in ("col_professor", "col_subjects", "col_classes",
                                     "col_students", "col_average", "col_pass", "col_fail",
                                     "col_pass_rate")]
    rows = [[p["professor"], p["subjects"], p["classes"], p["students"], p["average"],
             p["pass"], p["fail"], p["pass_rate"]] for p in analysis["professors"]]
    return headers, rows


def error_lines(lang, dataset):
    return [error_message(lang, e) for e in dataset["errors"]]


def export_sheets(lang, analysis, dataset, class_filter=None):
    """Excel report ke liye sab sheets (English naam, headers chosen zaban mein)."""
    h, r, _ = results_table(lang, analysis, class_filter)
    sheets = [("Results", h, r)]
    for name, fn in (("Classes", classes_table), ("Subjects", subjects_table),
                     ("Professors", professors_table)):
        h, r = fn(lang, analysis)
        sheets.append((name, h, r))
    sheets.append(("Errors", [tr(lang, "col_error")], [[m] for m in error_lines(lang, dataset)]))
    return sheets
