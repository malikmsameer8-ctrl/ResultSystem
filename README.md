# Examination Result Processing System

Desktop software (Python + Tkinter) that reads marks for **multiple classes, subjects and
professors**, validates them, assigns grades and ranks, draws charts and exports reports.

## Run
    pip install -r requirements.txt
    python desktop_app.py
Or build a double-click program: run `build_exe.bat` -> `dist\ResultProcessor.exe`.

## Accepted files: CSV, Excel (.xlsx), Word (.docx), PDF (text tables)
**Long format (recommended):** `Class | Roll No | Student Name | Subject | Professor | Marks`
**Wide format:** `name | maths | english | ...` (optional `class` column)
Try `Sample_Exam_Data.xlsx` (6 classes, 66 students, 11 professors, 3 deliberate errors).

## Architecture
| File | Role |
|---|---|
| processor.py | Backend: validation, grades, ranks, class/subject/professor statistics |
| file_loader.py | Reads CSV / Excel / Word / PDF into a table |
| report_tables.py | Turns analysis into tables (used by screen and export) |
| charts.py | Pass/Fail donut, grade bars, stacked bars (drawn on Tk canvas) |
| exporter.py | Saves Excel (5 sheets) or CSV report |
| i18n.py | Languages: English, Roman Urdu, Urdu |
| desktop_app.py | Frontend: window, tabs, buttons |
| test_processor.py | 17 automated tests (`python test_processor.py`) |
