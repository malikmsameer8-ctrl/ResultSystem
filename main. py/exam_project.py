"""
EXAMINATION RESULT PROCESSING SYSTEM
------------------------------------
Yeh program marks.csv file parhta hai, marks check karta hai,
grade nikalta hai, class summary dikhata hai aur
graded_results.csv file bana deta hai.

Chalane ka tareeqa (VS Code terminal mein):
    python exam_project.py
"""

import csv

# ---------------------------------------------------------
# STEP 1: GRADE NIKALNE KA FUNCTION
# Marks do, grade wapas milay. Upar se neeche check hota hai.
# ---------------------------------------------------------
def get_grade(mark):
    if mark >= 80:
        return "A"
    elif mark >= 70:
        return "B"
    elif mark >= 60:
        return "C"
    elif mark >= 50:
        return "D"
    elif mark >= 40:
        return "E"
    else:
        return "F"


# ---------------------------------------------------------
# STEP 2: MARKS CHECK KARNE KA FUNCTION
# Marks number hone chahiyen aur 0 se 100 ke beech.
# Yeh 2 cheezein wapas karta hai: (mark, ghalti)
# ---------------------------------------------------------
def validate_mark(raw):
    try:
        mark = float(raw)          # number mein badalne ki koshish
    except (ValueError, TypeError):
        return None, f"'{raw}' number nahi hai"

    if mark < 0 or mark > 100:
        return None, f"{mark:g} 0 se 100 ke beech nahi hai"

    return mark, None              # sab theek, koi ghalti nahi


# ---------------------------------------------------------
# STEP 3: AIK STUDENT KO PROCESS KARNA
# Har subject check karo, average nikalo, grade lagao.
# ---------------------------------------------------------
def process_student(row, subjects):
    errors = []    # is student ki ghalatiyan
    marks = {}     # is student ke theek marks

    for subject in subjects:
        mark, err = validate_mark(row[subject])
        if err:
            errors.append(f"{row['name']} / {subject}: {err}")
        else:
            marks[subject] = mark

    # Agar koi ghalti mili to student skip, ghalatiyan wapas
    if errors:
        return None, errors

    average = sum(marks.values()) / len(marks)

    # Pass tab hoga jab har subject mein 40 ya zyada ho
    if all(m >= 40 for m in marks.values()):
        status = "PASS"
    else:
        status = "FAIL"

    result = {"name": row["name"]}
    result.update(marks)                       # subjects ke marks
    result["average"] = round(average, 1)
    result["grade"] = get_grade(average)
    result["status"] = status
    return result, []


# ---------------------------------------------------------
# STEP 4: CLASS SUMMARY
# Poori class ke baare mein numbers.
# ---------------------------------------------------------
def print_summary(results, subjects):
    averages = [r["average"] for r in results]
    best = max(results, key=lambda r: r["average"])
    worst = min(results, key=lambda r: r["average"])
    passed = sum(1 for r in results if r["status"] == "PASS")

    print("\n===== CLASS SUMMARY =====")
    print("Total students   :", len(results))
    print("Class average    :", round(sum(averages) / len(averages), 1))
    print("Top student      :", best["name"], f"({best['average']})")
    print("Lowest student   :", worst["name"], f"({worst['average']})")
    print("Pass rate        :", round(100 * passed / len(results), 1), "%")

    print("\nHar subject ka average:")
    for s in subjects:
        subject_avg = sum(r[s] for r in results) / len(results)
        print(f"  {s:<10}: {subject_avg:.1f}")

    # Grade distribution: kitne students ko kaun sa grade mila
    print("\nGrade distribution:")
    counts = {}
    for r in results:
        counts[r["grade"]] = counts.get(r["grade"], 0) + 1
    for grade in sorted(counts):
        print(f"  {grade}: {counts[grade]} student(s)")


# ---------------------------------------------------------
# STEP 5: RESULT FILE MEIN SAVE KARNA
# ---------------------------------------------------------
def save_results(results):
    with open("graded_results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    print("\nResult save ho gaya: graded_results.csv")


# ---------------------------------------------------------
# STEP 6: MAIN - SAB KO JORNA
# ---------------------------------------------------------
def main():
    results = []       # theek students
    all_errors = []    # sab ghalatiyan

    try:
        with open("marks.csv") as f:
            reader = csv.DictReader(f)
            subjects = [c for c in reader.fieldnames if c != "name"]
            for row in reader:
                result, errors = process_student(row, subjects)
                if result:
                    results.append(result)
                all_errors.extend(errors)
    except FileNotFoundError:
        print("marks.csv nahi mili! Isay isi folder mein rakhein.")
        return

    if not results:
        print("Koi theek record nahi mila.")
        return

    print_summary(results, subjects)
    save_results(results)

    if all_errors:
        print(f"\n===== {len(all_errors)} GHALATIYAN (theek karke dobara chalayein) =====")
        for e in all_errors:
            print(" -", e)


main()
