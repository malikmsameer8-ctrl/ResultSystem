"""
processor.py  -  SOFTWARE KA DIMAAG / BACKEND (LOGIC)
=====================================================
Is file mein sirf hisab kitab hai. Koi window, button ya graph nahi.

Do formats samajhta hai:

1) LONG format (multiple classes + professors ke liye behtareen):
      Class | Roll No | Student Name | Subject | Professor | Marks
   (har student ki har subject ke liye aik row)

2) WIDE format (purana, simple):
      name | maths | english | science
   (aik student ki aik row, subjects columns mein; 'class' column optional)

Do kaam:
   load_dataset(table)            -> table (rows) ko check karke saaf data banata hai
   analyse(dataset, pass_mark)    -> grades, ranks, class/subject/professor ke stats
"""
import re

DEFAULT_PASS_MARK = 40
GRADE_BANDS = [(80, "A"), (70, "B"), (60, "C"), (50, "D"), (40, "E")]  # baqi "F"
GRADES = ["A", "B", "C", "D", "E", "F"]
NO_CLASS = "General"      # agar file mein class ka column na ho
NO_PROFESSOR = "-"        # agar professor ka naam na ho

# Column ke naam ki alag alag shaklein (header ke naam yahan se pehchane jate hain)
ALIASES = {
    "class": {"class", "section", "group", "batch", "class name", "program"},
    "roll": {"roll", "roll no", "rollno", "roll number", "id", "student id", "reg no",
             "registration no", "registration number"},
    "name": {"name", "student", "student name", "full name"},
    "subject": {"subject", "course", "subject name", "course name"},
    "professor": {"professor", "teacher", "instructor", "faculty", "lecturer", "prof"},
    "marks": {"marks", "mark", "score", "obtained", "obtained marks", "marks obtained"},
    "ignore": {"total", "average", "avg", "grade", "status", "rank", "result",
               "percentage", "%", "sr", "sr no", "s no", "#"},
}


# =====================================================================
#  Chhote helper functions
# =====================================================================
def get_grade(mark):
    """Marks (ya average) se grade nikalta hai."""
    for cutoff, grade in GRADE_BANDS:
        if mark >= cutoff:
            return grade
    return "F"


def validate_mark(raw):
    """Marks check karta hai. Wapas deta hai: (mark, error_code).
    error_code: None / 'empty' / 'not_number' / 'range'"""
    if raw is None or str(raw).strip() == "":
        return None, "empty"
    try:
        mark = float(str(raw).strip())
    except ValueError:
        return None, "not_number"
    if mark != mark or mark < 0 or mark > 100:     # mark != mark => NaN
        return None, "range"
    return mark, None


def clean_num(x):
    """78.0 -> 78, 78.456 -> 78.5 (screen aur file mein sundar dikhane ke liye)."""
    x = round(float(x), 1)
    return int(x) if x == int(x) else x


def _norm(header):
    return re.sub(r"[\s_.\-]+", " ", str(header or "").lower()).strip()


def _field_of(header):
    h = _norm(header)
    for field, names in ALIASES.items():
        if h in names:
            return field
    return None


def _cell(row, index):
    if index is None or index >= len(row):
        return ""
    value = row[index]
    return "" if value is None else str(value).strip()


# =====================================================================
#  1) DATA LOAD + VALIDATION
# =====================================================================
def load_dataset(table):
    """table = list of rows (pehli row header hai). Wapas deta hai dict:
       entries  : theek data (har student-subject ki aik entry)
       errors   : ghalatiyon ki list (har ghalti aik dict hai)
       subjects, classes, format ('long' ya 'wide'), rows_read
    Jis student mein aik bhi ghalti ho, us ke poore marks skip ho jate hain."""
    if not table or len(table) < 2:
        return {"entries": [], "errors": [], "subjects": [], "classes": [],
                "format": None, "rows_read": 0, "fatal": "empty"}

    header = table[0]
    cols = {}                     # field -> column index
    for i, h in enumerate(header):
        field = _field_of(h)
        if field and field not in cols:
            cols[field] = i

    is_long = "subject" in cols and "marks" in cols
    if not is_long and "name" not in cols:
        return {"entries": [], "errors": [], "subjects": [], "classes": [],
                "format": None, "rows_read": 0, "fatal": "no_columns"}
    if is_long and "name" not in cols and "roll" not in cols:
        return {"entries": [], "errors": [], "subjects": [], "classes": [],
                "format": None, "rows_read": 0, "fatal": "no_columns"}

    # WIDE format mein jo columns pehchane nahi gaye wohi subjects hain
    subject_cols = []
    if not is_long:
        known = set(cols.values())
        for i, h in enumerate(header):
            if i not in known and _field_of(h) is None and str(h or "").strip():
                subject_cols.append((i, str(h).strip()))
        if not subject_cols:
            return {"entries": [], "errors": [], "subjects": [], "classes": [],
                    "format": None, "rows_read": 0, "fatal": "no_columns"}

    raw_entries, errors, bad_students, seen = [], [], set(), set()
    rows_read = 0

    for line_no, row in enumerate(table[1:], start=2):
        if not any(str(c or "").strip() for c in row):
            continue                                   # khali row
        rows_read += 1
        cls = _cell(row, cols.get("class")) or NO_CLASS
        roll = _cell(row, cols.get("roll"))
        name = _cell(row, cols.get("name")) or roll
        if not name:
            errors.append({"code": "no_name", "row": line_no, "student": "",
                           "subject": "", "value": ""})
            continue
        key = (cls, roll or name)

        if is_long:
            pairs = [(_cell(row, cols["subject"]), _cell(row, cols.get("professor")) or NO_PROFESSOR,
                      row[cols["marks"]] if cols["marks"] < len(row) else None)]
        else:
            pairs = [(sub, NO_PROFESSOR, row[i] if i < len(row) else None) for i, sub in subject_cols]

        for subject, professor, raw in pairs:
            if not subject:
                errors.append({"code": "no_subject", "row": line_no, "student": name,
                               "subject": "", "value": ""})
                bad_students.add(key)
                continue
            if (key, subject.lower()) in seen:
                errors.append({"code": "duplicate", "row": line_no, "student": name,
                               "subject": subject, "value": ""})
                bad_students.add(key)
                continue
            seen.add((key, subject.lower()))
            mark, code = validate_mark(raw)
            if code:
                errors.append({"code": code, "row": line_no, "student": name,
                               "subject": subject, "value": "" if raw is None else str(raw)})
                bad_students.add(key)
                continue
            raw_entries.append({"key": key, "class": cls, "roll": roll, "name": name,
                                "subject": subject, "professor": professor, "mark": mark})

    entries = [e for e in raw_entries if e["key"] not in bad_students]
    return {
        "entries": entries,
        "errors": errors,
        "subjects": sorted({e["subject"] for e in entries}),
        "classes": sorted({e["class"] for e in entries}),
        "format": "long" if is_long else "wide",
        "rows_read": rows_read,
        "fatal": None,
    }


# =====================================================================
#  2) ANALYSIS (grades, rank, class / subject / professor stats)
# =====================================================================
def _mean(values):
    return sum(values) / len(values) if values else 0


def _rate(part, whole):
    return round(100 * part / whole, 1) if whole else 0


def analyse(dataset, pass_mark=DEFAULT_PASS_MARK, class_name=None):
    """Poora hisab. class_name=None ka matlab sab classes."""
    entries = [e for e in dataset["entries"] if class_name is None or e["class"] == class_name]

    # ---- har student ka result ----
    students = {}
    for e in entries:
        s = students.setdefault(e["key"], {
            "class": e["class"], "roll": e["roll"], "name": e["name"],
            "marks": {}, "professors": {}})
        s["marks"][e["subject"]] = e["mark"]
        s["professors"][e["subject"]] = e["professor"]

    results = []
    for s in students.values():
        marks = s["marks"]
        average = _mean(list(marks.values()))
        failed = [sub for sub, m in marks.items() if m < pass_mark]
        results.append({
            "class": s["class"], "roll": s["roll"], "name": s["name"],
            "marks": marks, "professors": s["professors"],
            "subjects": len(marks),
            "total": clean_num(sum(marks.values())),
            "average": clean_num(average),
            "grade": get_grade(average),
            "status": "FAIL" if failed else "PASS",
            "failed": failed,
        })

    # ---- class ke andar rank (barabar average = barabar rank) ----
    by_class = {}
    for r in results:
        by_class.setdefault(r["class"], []).append(r)
    for group in by_class.values():
        group.sort(key=lambda r: r["average"], reverse=True)
        for position, r in enumerate(group, start=1):
            if position > 1 and r["average"] == group[position - 2]["average"]:
                r["rank"] = group[position - 2]["rank"]
            else:
                r["rank"] = position
    results.sort(key=lambda r: (r["class"], r["rank"], r["name"]))

    # ---- class stats ----
    class_stats = []
    for cls in sorted(by_class):
        group = by_class[cls]
        passed = sum(1 for r in group if r["status"] == "PASS")
        top = max(group, key=lambda r: r["average"])
        class_stats.append({
            "class": cls, "students": len(group),
            "average": clean_num(_mean([r["average"] for r in group])),
            "highest": clean_num(max(r["average"] for r in group)),
            "lowest": clean_num(min(r["average"] for r in group)),
            "pass": passed, "fail": len(group) - passed,
            "pass_rate": _rate(passed, len(group)),
            "top_student": top["name"],
        })

    # ---- subject stats ----
    by_subject = {}
    for e in entries:
        by_subject.setdefault(e["subject"], []).append(e)
    subject_stats = []
    for sub in sorted(by_subject):
        group = by_subject[sub]
        marks = [e["mark"] for e in group]
        passed = sum(1 for m in marks if m >= pass_mark)
        profs = sorted({e["professor"] for e in group if e["professor"] != NO_PROFESSOR})
        subject_stats.append({
            "subject": sub, "professors": ", ".join(profs) or NO_PROFESSOR,
            "classes": ", ".join(sorted({e["class"] for e in group})),
            "students": len(group), "average": clean_num(_mean(marks)),
            "highest": clean_num(max(marks)), "lowest": clean_num(min(marks)),
            "pass": passed, "fail": len(marks) - passed,
            "pass_rate": _rate(passed, len(marks)),
        })

    # ---- professor stats ----
    by_prof = {}
    for e in entries:
        if e["professor"] != NO_PROFESSOR:
            by_prof.setdefault(e["professor"], []).append(e)
    prof_stats = []
    for prof in sorted(by_prof):
        group = by_prof[prof]
        marks = [e["mark"] for e in group]
        passed = sum(1 for m in marks if m >= pass_mark)
        prof_stats.append({
            "professor": prof,
            "subjects": ", ".join(sorted({e["subject"] for e in group})),
            "classes": ", ".join(sorted({e["class"] for e in group})),
            "students": len({e["key"] for e in group}),
            "average": clean_num(_mean(marks)),
            "pass": passed, "fail": len(marks) - passed,
            "pass_rate": _rate(passed, len(marks)),
        })

    # ---- overall summary ----
    summary = None
    if results:
        passed = sum(1 for r in results if r["status"] == "PASS")
        grade_counts = {g: 0 for g in GRADES}
        for r in results:
            grade_counts[r["grade"]] += 1
        summary = {
            "students": len(results),
            "average": clean_num(_mean([r["average"] for r in results])),
            "pass": passed, "fail": len(results) - passed,
            "pass_rate": _rate(passed, len(results)),
            "top": max(results, key=lambda r: r["average"]),
            "lowest": min(results, key=lambda r: r["average"]),
            "grade_counts": grade_counts,
        }

    return {"students": results, "classes": class_stats, "subjects": subject_stats,
            "professors": prof_stats, "summary": summary, "pass_mark": pass_mark}
