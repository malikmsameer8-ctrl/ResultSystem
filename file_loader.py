"""
file_loader.py  -  KOI BHI FILE PARHNE WALA HISSA
=================================================
CSV, Excel (.xlsx), Word (.docx) aur PDF se table nikalta hai.
Wapas deta hai: rows ki list (pehli row = header).
Masla ho to FileLoadError uthata hai, jis ka 'code' screen par translate hota hai.
"""
import csv
import os
import re

SUPPORTED = (".csv", ".txt", ".tsv", ".xlsx", ".xlsm", ".docx", ".pdf")


class FileLoadError(Exception):
    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}")
        self.code = code        # unsupported / missing_lib / empty / read_failed / scanned
        self.detail = detail


def _text(value):
    """Cell ki value ko saaf text banata hai (78.0 -> 78)."""
    if value is None:
        return ""
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return re.sub(r"\s+", " ", str(value)).strip()


def _merge_tables(tables):
    """Kai tables (PDF/Word ke har page ka table) ko aik bana deta hai.
    Dobara aayi hui header row skip kar deta hai."""
    merged = []
    for table in tables:
        for row in table:
            cells = [_text(c) for c in row]
            if not any(cells):
                continue
            if merged and cells == merged[0]:
                continue
            merged.append(cells)
    return merged


def _lines_to_rows(lines):
    """Agar table na mile to text ki lines ko tukron mein torta hai
    (tab, 2+ spaces ya comma se)."""
    rows = []
    for line in lines:
        parts = [p.strip() for p in re.split(r"\t|\s{2,}|,", line.strip()) if p.strip()]
        if len(parts) >= 2:
            rows.append(parts)
    return rows


# ------------------------------- CSV -------------------------------
def _read_csv(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    return [[_text(c) for c in row] for row in csv.reader(text.splitlines(), dialect)]


# ------------------------------- Excel -------------------------------
def _read_xlsx(path):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise FileLoadError("missing_lib", "openpyxl")
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb.worksheets[0]            # pehli sheet
        return [[_text(c) for c in row] for row in ws.iter_rows(values_only=True)]
    finally:
        wb.close()


# ------------------------------- Word -------------------------------
def _read_docx(path):
    try:
        import docx
    except ImportError:
        raise FileLoadError("missing_lib", "python-docx")
    document = docx.Document(path)
    tables = [[[cell.text for cell in row.cells] for row in t.rows] for t in document.tables]
    rows = _merge_tables(tables)
    if rows:
        return rows
    return _lines_to_rows([p.text for p in document.paragraphs])


# ------------------------------- PDF -------------------------------
def _read_pdf(path):
    try:
        import pdfplumber
    except ImportError:
        raise FileLoadError("missing_lib", "pdfplumber")
    tables, lines = [], []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            tables.extend(page.extract_tables())
            lines.extend((page.extract_text() or "").splitlines())
    rows = _merge_tables(tables)
    if rows:
        return rows
    rows = _lines_to_rows(lines)
    if not rows and not lines:
        raise FileLoadError("scanned")     # shayad scan ki hui tasveer wali PDF
    return rows


# ------------------------------- Main -------------------------------
def read_table(path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in SUPPORTED:
        raise FileLoadError("unsupported", ext or "?")
    try:
        if ext in (".csv", ".txt", ".tsv"):
            table = _read_csv(path)
        elif ext in (".xlsx", ".xlsm"):
            table = _read_xlsx(path)
        elif ext == ".docx":
            table = _read_docx(path)
        else:
            table = _read_pdf(path)
    except FileLoadError:
        raise
    except Exception as e:
        raise FileLoadError("read_failed", str(e))
    if not table:
        raise FileLoadError("empty")
    return table
