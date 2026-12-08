"""
Examination Result Processing System
------------------------------------
Validates marks, computes grades and prepares class summaries.
Concepts used: conditionals, lists, dictionaries, functions, file handling.
Run in PyScripter: open this file and press Ctrl+F9.
"""
import csv
import os
import time

# Script ke folder ko working directory banao taake CSV files hamesha mil jayein
os.chdir(os.path.dirname(os.path.abspath(__file__)))

SUBJECTS = ["Math", "Physics", "English", "Computer"]
PASS_MARKS = 40          # har subject mein pass hone ke liye minimum marks
INPUT_FILE = "students.csv"
OUTPUT_FILE = "results.csv"

# Grade boundaries: (minimum percentage, grade)
GRADE_BOUNDARIES = [
    (90, "A+"),
    (80, "A"),
    (70, "B"),
    (60, "C"),
    (50, "D"),
    (40, "E"),
]


# ---------- 1. Validation ----------
def validate_marks(marks):
    """Marks 0-100 ke beech number hon to float return karo, warna None."""
    try:
        marks = float(marks)
    except (ValueError, TypeError):
        return None
    if 0 <= marks <= 100:
        return marks
    return None


# ---------- 2. Grade calculation ----------
def calculate_grade(percentage):
    for minimum, grade in GRADE_BOUNDARIES:
        if percentage >= minimum:
            return grade
    return "F"


# ---------- 3. Ek student process karna ----------
def process_student(student):
    total = sum(student["marks"])
    percentage = total / (len(SUBJECTS) * 100) * 100
    student["total"] = total
    student["percentage"] = round(percentage, 2)
    student["grade"] = calculate_grade(percentage)
    # Pass tab hoga jab har subject mein kam az kam PASS_MARKS hon
    if min(student["marks"]) >= PASS_MARKS:
        student["status"] = "Pass"
    else:
        student["status"] = "Fail"
        student["grade"] = "F"
    return student


def process_all(students):
    start = time.time()
    students = [process_student(s) for s in students]
    elapsed = time.time() - start
    print(f"{len(students)} students process hue. Time: {elapsed:.6f} seconds")
    return students


# ---------- 4. Keyboard se input ----------
def input_student():
    name = input("Student ka naam: ").strip()
    roll = input("Roll number: ").strip()
    marks_list = []
    for subject in SUBJECTS:
        while True:
            m = validate_marks(input(f"{subject} ke marks (0-100): "))
            if m is None:
                print("  Ghalat input! 0 se 100 ke beech number daalein.")
            else:
                marks_list.append(m)
                break
    return {"name": name, "roll": roll, "marks": marks_list}


# ---------- 5. File se data parhna ----------
def load_from_file(filename):
    students = []
    errors = 0
    try:
        with open(filename, "r", newline="") as f:
            reader = csv.reader(f)
            next(reader, None)  # header skip
            for line_no, row in enumerate(reader, start=2):
                if len(row) < 2 + len(SUBJECTS):
                    print(f"Line {line_no}: data adhoora hai, skip kiya.")
                    errors += 1
                    continue
                name, roll = row[0].strip(), row[1].strip()
                marks = [validate_marks(x) for x in row[2:2 + len(SUBJECTS)]]
                if None in marks:
                    print(f"Line {line_no}: {name} ({roll}) ke marks ghalat hain, skip kiya.")
                    errors += 1
                    continue
                students.append({"name": name, "roll": roll, "marks": marks})
    except FileNotFoundError:
        print(f"File '{filename}' nahi mili!")
    print(f"{len(students)} students load hue, {errors} errors pakre gaye.")
    return students


# ---------- 6. Result table ----------
def show_results(students):
    print(f"\n{'Roll':<6}{'Name':<12}{'Total':>7}{'%':>8}{'Grade':>7}{'Status':>8}")
    print("-" * 48)
    for s in students:
        print(f"{s['roll']:<6}{s['name']:<12}{s['total']:>7.0f}"
              f"{s['percentage']:>8.2f}{s['grade']:>7}{s['status']:>8}")


# ---------- 7. Class summary ----------
def class_summary(students):
    if not students:
        print("Koi data nahi.")
        return
    percentages = [s["percentage"] for s in students]
    passed = [s for s in students if s["status"] == "Pass"]
    topper = max(students, key=lambda s: s["percentage"])
    lowest = min(students, key=lambda s: s["percentage"])

    grade_count = {}
    for s in students:
        grade_count[s["grade"]] = grade_count.get(s["grade"], 0) + 1

    print("\n===== CLASS SUMMARY =====")
    print(f"Total students  : {len(students)}")
    print(f"Class average   : {sum(percentages) / len(percentages):.2f}%")
    print(f"Highest         : {topper['name']} ({topper['percentage']}%)")
    print(f"Lowest          : {lowest['name']} ({lowest['percentage']}%)")
    print(f"Pass / Fail     : {len(passed)} / {len(students) - len(passed)}")
    print(f"Pass percentage : {len(passed) / len(students) * 100:.1f}%")
    print("Grade distribution:")
    for _, g in GRADE_BOUNDARIES + [(0, "F")]:
        print(f"  {g:<3}: {'*' * grade_count.get(g, 0)} ({grade_count.get(g, 0)})")

    print("\nSubject-wise average / topper:")
    for i, subject in enumerate(SUBJECTS):
        avg = sum(s["marks"][i] for s in students) / len(students)
        best = max(students, key=lambda s: s["marks"][i])
        print(f"  {subject:<9}: avg {avg:6.2f} | top {best['name']} ({best['marks'][i]:.0f})")


# ---------- 8. Search ----------
def search_student(students):
    roll = input("Roll number likhein: ").strip()
    for s in students:
        if s["roll"] == roll:
            print(f"\n{s['name']} (Roll {s['roll']})")
            for subject, m in zip(SUBJECTS, s["marks"]):
                print(f"  {subject:<9}: {m:.0f}")
            print(f"  Total {s['total']:.0f} | {s['percentage']}% | "
                  f"Grade {s['grade']} | {s['status']}")
            return
    print("Is roll number ka student nahi mila.")


# ---------- 9. Results save ----------
def save_results(students, filename):
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Roll", "Name"] + SUBJECTS +
                        ["Total", "Percentage", "Grade", "Status"])
        for s in students:
            writer.writerow([s["roll"], s["name"]] + s["marks"] +
                            [s["total"], s["percentage"], s["grade"], s["status"]])
    print(f"Results '{filename}' mein save ho gaye.")


# ---------- 10. Main menu ----------
def main():
    students = []
    processed = False
    while True:
        print("\n--- Examination Result Processing System ---")
        print("1. Student manually add karein")
        print("2. File (students.csv) se data load karein")
        print("3. Results process karein aur dikhayein")
        print("4. Class summary dekhein")
        print("5. Roll number se student search karein")
        print("6. Results file mein save karein")
        print("7. Exit")
        choice = input("Option chunein: ").strip()

        if choice == "1":
            students.append(input_student())
            processed = False
        elif choice == "2":
            students = load_from_file(INPUT_FILE)
            processed = False
        elif choice in ("3", "4", "5", "6"):
            if not students:
                print("Pehle data add ya load karein (option 1 ya 2).")
                continue
            if not processed:
                students = process_all(students)
                processed = True
            if choice == "3":
                show_results(students)
            elif choice == "4":
                class_summary(students)
            elif choice == "5":
                search_student(students)
            else:
                save_results(students, OUTPUT_FILE)
        elif choice == "7":
            print("Allah Hafiz!")
            break
        else:
            print("Ghalat option!")


if __name__ == "__main__":
    main()
