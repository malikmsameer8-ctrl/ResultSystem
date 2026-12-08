"""
charts.py  -  GRAPHS BANANE WALA HISSA
======================================
Bina kisi extra library ke, seedhe Tkinter canvas par graphs draw karta hai:
   draw_bars    - seedhay bars (average marks, grades wagaira)
   draw_stacked - upar neeche bars (pass + fail aik bar mein)
   draw_donut   - gol chart (pass vs fail)
'canvas' koi bhi cheez ho sakti hai jis mein create_text / create_rectangle wagaira hon,
isi liye in functions ko test karna aasan hai.
"""
import math

FONT = "Segoe UI"
TEXT = "#2C3E50"
MUTED = "#7F8C8D"
GRID = "#E3E8EE"
BG = "#FFFFFF"
PASS_COLOR = "#27AE60"
FAIL_COLOR = "#E74C3C"
BAR_COLOR = "#2E86DE"
PALETTE = ["#2E86DE", "#27AE60", "#F39C12", "#8E44AD", "#E74C3C", "#16A085", "#D35400", "#2C3E50"]
GRADE_COLORS = {"A": "#27AE60", "B": "#7FCB5B", "C": "#F1C40F", "D": "#F39C12",
                "E": "#E67E22", "F": "#E74C3C"}


# ----------------------------- chhote helpers -----------------------------
def _nice_ceiling(value):
    """Graph ki upari hadd gol number banata hai (4 barabar hisson mein bantne wali).
    73 -> 80, 100 -> 100, 11 -> 12"""
    if value <= 0:
        return 1
    need = value / 4.0
    k = math.floor(math.log10(need))
    for m in (1, 2, 2.5, 3, 4, 5, 6, 8):
        if m * 10 ** k >= need - 1e-9:
            return round(4 * m * 10 ** k, 10)
    return round(40 * 10 ** k, 10)


def _fmt_default(v):
    return f"{v:g}"


def _wrap(label, width):
    """Lambay naam ko 2 lines mein torta hai aur zaroorat par chhota karta hai."""
    label = str(label)
    width = max(4, width)

    def cut(s):
        return s if len(s) <= width else s[: width - 1] + ".."

    if len(label) <= width or " " not in label:
        return cut(label)
    words, line1, i = label.split(" "), "", 0
    while i < len(words) and len((line1 + " " + words[i]).strip()) <= width:
        line1 = (line1 + " " + words[i]).strip()
        i += 1
    rest = " ".join(words[i:])
    if not line1:
        return cut(label)
    return line1 + ("\n" + cut(rest) if rest else "")


def _title(canvas, text):
    canvas.create_text(14, 12, text=text, anchor="nw", fill=TEXT, font=(FONT, 11, "bold"))


def _empty(canvas, w, h, text):
    canvas.create_text(w / 2, h / 2, text=text, fill=MUTED, font=(FONT, 11))


def _grid(canvas, left, right, top, bottom, ymax, fmt):
    for i in range(5):
        y = bottom - (bottom - top) * i / 4
        canvas.create_line(left, y, right, y, fill=GRID)
        canvas.create_text(left - 6, y, text=fmt(ymax * i / 4), anchor="e",
                           fill=MUTED, font=(FONT, 8))


# ----------------------------- BARS -----------------------------
def draw_bars(canvas, w, h, title, labels, values, colors=None, max_value=None,
              fmt=None, empty_text="No data"):
    canvas.delete("all")
    _title(canvas, title)
    if w < 140 or h < 120:
        return
    if not labels:
        _empty(canvas, w, h, empty_text)
        return
    fmt = fmt or _fmt_default
    left, right, top, bottom = 46, w - 14, 46, h - 46
    ymax = max_value or _nice_ceiling(max(values))
    _grid(canvas, left, right, top, bottom, ymax, fmt)

    n = len(labels)
    slot = (right - left) / n
    bar_w = max(6, min(slot * 0.62, 72))
    font_size = 8 if n > 10 else 9
    for i, (label, value) in enumerate(zip(labels, values)):
        cx = left + slot * (i + 0.5)
        bar_h = (bottom - top) * min(value, ymax) / ymax
        color = (colors[i % len(colors)] if isinstance(colors, (list, tuple))
                 else colors or BAR_COLOR)
        if bar_h > 0:
            canvas.create_rectangle(cx - bar_w / 2, bottom - bar_h, cx + bar_w / 2, bottom,
                                    fill=color, outline="")
        canvas.create_text(cx, bottom - bar_h - 4, text=fmt(value), anchor="s",
                           fill=TEXT, font=(FONT, font_size, "bold"))
        canvas.create_text(cx, bottom + 6, text=_wrap(label, int(slot / 6.2)), anchor="n",
                           justify="center", fill=TEXT, font=(FONT, font_size))
    canvas.create_line(left, bottom, right, bottom, fill=MUTED)


# ----------------------------- STACKED -----------------------------
def draw_stacked(canvas, w, h, title, labels, series, empty_text="No data"):
    """series = [(naam, [values...], rang), ...]  (neeche se upar ki taraf)"""
    canvas.delete("all")
    _title(canvas, title)
    if w < 140 or h < 120:
        return
    if not labels:
        _empty(canvas, w, h, empty_text)
        return
    left, right, top, bottom = 46, w - 14, 46, h - 46
    totals = [sum(s[1][i] for s in series) for i in range(len(labels))]
    ymax = _nice_ceiling(max(totals))
    _grid(canvas, left, right, top, bottom, ymax, _fmt_default)

    n = len(labels)
    slot = (right - left) / n
    bar_w = max(6, min(slot * 0.62, 72))
    font_size = 8 if n > 10 else 9
    for i, label in enumerate(labels):
        cx = left + slot * (i + 0.5)
        y = bottom
        for _, values, color in series:
            seg_h = (bottom - top) * values[i] / ymax
            if seg_h > 0:
                canvas.create_rectangle(cx - bar_w / 2, y - seg_h, cx + bar_w / 2, y,
                                        fill=color, outline="")
                if seg_h >= 15:
                    canvas.create_text(cx, y - seg_h / 2, text=_fmt_default(values[i]),
                                       fill="#FFFFFF", font=(FONT, font_size, "bold"))
            y -= seg_h
        canvas.create_text(cx, bottom + 6, text=_wrap(label, int(slot / 6.2)), anchor="n",
                           justify="center", fill=TEXT, font=(FONT, font_size))
    canvas.create_line(left, bottom, right, bottom, fill=MUTED)

    # legend (upar right)
    x = w - 14
    for name, _, color in reversed(series):
        x -= len(str(name)) * 7 + 22
        canvas.create_rectangle(x, 15, x + 11, 26, fill=color, outline="")
        canvas.create_text(x + 16, 14, text=name, anchor="nw", fill=TEXT, font=(FONT, 9))


# ----------------------------- DONUT -----------------------------
def draw_donut(canvas, w, h, title, parts, center_text="", empty_text="No data"):
    """parts = [(naam, value, rang), ...]"""
    canvas.delete("all")
    _title(canvas, title)
    if w < 140 or h < 120:
        return
    total = sum(p[1] for p in parts)
    if total <= 0:
        _empty(canvas, w, h, empty_text)
        return

    d = max(60, min(h - 70, w * 0.48))
    x0, y0 = 28, 44 + (h - 44 - d) / 2
    x1, y1 = x0 + d, y0 + d

    angle = 90.0
    visible = [p for p in parts if p[1] > 0]
    if len(visible) == 1:
        canvas.create_oval(x0, y0, x1, y1, fill=visible[0][2], outline="")
    else:
        for _, value, color in visible:
            sweep = 360.0 * value / total
            canvas.create_arc(x0, y0, x1, y1, start=angle, extent=-sweep,
                              fill=color, outline=BG, width=2, style="pieslice")
            angle -= sweep
    hole = d * 0.30
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    canvas.create_oval(cx - hole, cy - hole, cx + hole, cy + hole, fill=BG, outline="")
    if center_text:
        canvas.create_text(cx, cy, text=center_text, fill=TEXT, font=(FONT, 15, "bold"))

    lx = x1 + 28
    ly = cy - 18 * len(parts) / 2
    for name, value, color in parts:
        percent = 100 * value / total
        canvas.create_rectangle(lx, ly + 2, lx + 13, ly + 15, fill=color, outline="")
        canvas.create_text(lx + 20, ly, text=f"{name}: {_fmt_default(value)} ({percent:.0f}%)",
                           anchor="nw", fill=TEXT, font=(FONT, 10))
        ly += 22
