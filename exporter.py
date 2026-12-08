"""
exporter.py  -  REPORT SAVE KARNE WALA HISSA
============================================
sheets = [(sheet ka naam, [headers], [[row], [row], ...]), ...]
   .xlsx  -> har sheet alag tab mein (sundar header ke sath)
   .csv   -> sirf pehli sheet
"""
import csv
import os


def save_tables(path, sheets):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        _save_csv(path, sheets[0])
    else:
        _save_xlsx(path, sheets)


def _save_csv(path, sheet):
    _, headers, rows = sheet
    # utf-8-sig: Excel mein Urdu/English dono theek khulte hain
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _save_xlsx(path, sheets):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    for name, headers, rows in sheets:
        ws = wb.create_sheet(title=name[:31])
        ws.append(list(headers))
        for row in rows:
            ws.append(list(row))
        for cell in ws[1]:
            cell.font = Font(name="Arial", bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E79")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for col_index in range(1, len(headers) + 1):
            letter = get_column_letter(col_index)
            longest = max([len(str(headers[col_index - 1]))] +
                          [len(str(r[col_index - 1])) for r in rows[:300]])
            ws.column_dimensions[letter].width = min(max(10, longest + 3), 55)
        ws.freeze_panes = "A2"
    wb.save(path)
