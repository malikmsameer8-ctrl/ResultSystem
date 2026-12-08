"""
desktop_app.py  -  DESKTOP SOFTWARE KI WINDOW (FRONTEND)
========================================================
Chalane ka tareeqa:  python desktop_app.py

Files ka kaam:
   processor.py     dimaag: marks check, grade, rank, class/subject/professor stats
   file_loader.py   CSV / Excel / Word / PDF parhna
   report_tables.py hisab ko tables mein badalna (screen + report dono ke liye)
   charts.py        graphs draw karna
   exporter.py      Excel / CSV report save karna
   i18n.py          zabanein (English, Roman Urdu, Urdu)
   desktop_app.py   yeh file: window, buttons, tabs
"""
import json
import os
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import charts
import exporter
import report_tables as rt
from file_loader import FileLoadError, SUPPORTED, read_table
from i18n import DEFAULT_LANGUAGE, LANGUAGES, tr
from processor import DEFAULT_PASS_MARK, GRADES, analyse, load_dataset

# ---------------------------- Rang aur font ----------------------------
FONT = "Segoe UI"
BG = "#F4F6F9"
PRIMARY = "#1F4E79"
ACCENT = "#2E86DE"
CARD = "#FFFFFF"
TEXT = "#2C3E50"
MUTED = "#7F8C8D"
GOOD = "#27AE60"
BAD = "#C0392B"

SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".result_processor_settings.json")


def resource_path(name):
    """Icon ki file dhoondta hai (.exe ke andar bhi kaam karta hai)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def load_language():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            lang = json.load(f).get("language")
        return lang if lang in dict(LANGUAGES) else DEFAULT_LANGUAGE
    except Exception:
        return DEFAULT_LANGUAGE


def save_language(lang):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump({"language": lang}, f)
    except Exception:
        pass


class ChartCanvas(tk.Canvas):
    """Aik graph ka dabba. Window ka size badle to graph khud dobara banta hai."""

    def __init__(self, parent):
        super().__init__(parent, bg=charts.BG, highlightthickness=1,
                         highlightbackground="#DDE3EA", height=180)
        self.painter = None
        self.bind("<Configure>", lambda e: self.redraw())

    def set_painter(self, painter):
        self.painter = painter
        self.redraw()

    def redraw(self):
        if self.painter:
            self.painter(self, self.winfo_width(), self.winfo_height())


class ResultApp(tk.Tk):
    def __init__(self):
        super().__init__()
        # window ko screen ke andar rakhna (chhoti laptop screen par bhi theek rahe)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{min(1200, sw - 40)}x{min(780, sh - 100)}+20+10")
        self.minsize(min(960, sw - 40), min(600, sh - 100))
        self.configure(bg=BG)
        try:
            self.state("zoomed")       # Windows par shuru mein poori screen
        except Exception:
            pass
        try:
            self.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass

        # ---- software ki yaaddasht ----
        self.lang = load_language()
        self.dataset = None          # file se parha hua saaf data
        self.analysis = None         # hisab ke natayij
        self.path = None
        self.elapsed = 0.0
        self.class_filter = None     # None = sab classes
        self.status_idx = 0          # 0 sab, 1 pass, 2 fail
        self.pass_var = tk.StringVar(value=str(DEFAULT_PASS_MARK))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.fill_results())
        self._sort_rev = {}

        self.option_add("*TCombobox*Listbox.font", (FONT, 11))
        self.setup_style()
        self.build_ui()

    def t(self, key, **kw):
        return tr(self.lang, key, **kw)

    # ============================ Design (style) ============================
    def setup_style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Accent.TButton", font=(FONT, 11, "bold"), foreground="white",
                    background=ACCENT, borderwidth=0, padding=(14, 7))
        s.map("Accent.TButton", background=[("active", "#1B6FBF"), ("pressed", "#165A9C")])
        s.configure("Green.TButton", font=(FONT, 11, "bold"), foreground="white",
                    background=GOOD, borderwidth=0, padding=(14, 7))
        s.map("Green.TButton", background=[("active", "#1E8E4E"), ("pressed", "#187A42")])
        s.configure("Treeview", font=(FONT, 10), rowheight=27, background=CARD,
                    fieldbackground=CARD, foreground=TEXT, borderwidth=0)
        s.configure("Treeview.Heading", font=(FONT, 10, "bold"), background=PRIMARY,
                    foreground="white", padding=6, relief="flat")
        s.map("Treeview.Heading", background=[("active", "#2A6099")])
        s.map("Treeview", background=[("selected", "#BBD7F5")], foreground=[("selected", TEXT)])
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", font=(FONT, 11, "bold"), padding=(18, 8),
                    background="#DDE3EA", foreground=TEXT)
        s.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", PRIMARY)])

    # ============================ Poori screen banana ============================
    def build_ui(self):
        """Poori screen naye sire se banata hai (zaban badalne par bhi yahi chalta hai)."""
        previous_tab = 0
        if hasattr(self, "nb"):
            try:
                previous_tab = self.nb.index("current")
            except Exception:
                pass
        for child in self.winfo_children():
            child.destroy()

        self.title(self.t("app_title"))
        self.status = tk.StringVar(value=self.t("status_ready"))
        self.detail_var = tk.StringVar(value=self.t("welcome_text"))

        self.build_header()
        self.build_toolbar()
        tk.Label(self, textvariable=self.status, anchor="w", bg="#E3E8EE", fg=MUTED,
                 font=(FONT, 9), padx=12, pady=4).pack(fill="x", side="bottom")
        self.build_tabs()
        try:
            self.nb.select(previous_tab)
        except Exception:
            pass

        if self.dataset:
            self.populate_class_combo()
            self.refresh_views()
        else:
            self.refresh_views()

    def build_header(self):
        head = tk.Frame(self, bg=PRIMARY)
        head.pack(fill="x")
        tk.Label(head, text=self.t("app_title"), bg=PRIMARY, fg="white",
                 font=(FONT, 19, "bold")).pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(head, text=self.t("subtitle"), bg=PRIMARY, fg="#BFD7EE",
                 font=(FONT, 10)).pack(anchor="w", padx=20, pady=(0, 12))

    def build_toolbar(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=14, pady=(12, 4))

        ttk.Button(bar, text=self.t("btn_open"), style="Accent.TButton",
                   command=self.open_file).pack(side="left")

        tk.Label(bar, text=self.t("lbl_pass_marks"), bg=BG, fg=TEXT,
                 font=(FONT, 11)).pack(side="left", padx=(18, 6))
        ttk.Spinbox(bar, from_=0, to=100, width=5, textvariable=self.pass_var,
                    font=(FONT, 11)).pack(side="left")
        ttk.Button(bar, text=self.t("btn_recalc"), style="Accent.TButton",
                   command=self.recompute).pack(side="left", padx=8)

        tk.Label(bar, text=self.t("lbl_class"), bg=BG, fg=TEXT,
                 font=(FONT, 11)).pack(side="left", padx=(14, 6))
        self.class_combo = ttk.Combobox(bar, state="readonly", width=16, font=(FONT, 11),
                                        values=[self.t("all_classes")])
        self.class_combo.current(0)
        self.class_combo.pack(side="left")
        self.class_combo.bind("<<ComboboxSelected>>", self.on_class_change)

        # right side
        ttk.Button(bar, text=self.t("btn_save"), style="Green.TButton",
                   command=self.save_report).pack(side="right")
        self.lang_combo = ttk.Combobox(bar, state="readonly", width=11, font=(FONT, 11),
                                       values=[name for _, name in LANGUAGES])
        self.lang_combo.current([code for code, _ in LANGUAGES].index(self.lang))
        self.lang_combo.pack(side="right", padx=(0, 14))
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language_change)
        tk.Label(bar, text=self.t("lbl_language"), bg=BG, fg=TEXT,
                 font=(FONT, 11)).pack(side="right", padx=(0, 6))

    def build_tabs(self):
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=14, pady=(6, 8))

        dash = tk.Frame(self.nb, bg=BG)
        results = tk.Frame(self.nb, bg=BG)
        classes = tk.Frame(self.nb, bg=BG)
        subjects = tk.Frame(self.nb, bg=BG)
        profs = tk.Frame(self.nb, bg=BG)
        errors = tk.Frame(self.nb, bg=BG)
        self.errors_tab = errors
        for frame, key in ((dash, "tab_dashboard"), (results, "tab_results"),
                           (classes, "tab_classes"), (subjects, "tab_subjects"),
                           (profs, "tab_professors"), (errors, "tab_errors")):
            self.nb.add(frame, text=self.t(key))

        self.build_dashboard(dash)
        self.build_results_tab(results)
        self.tree_classes, self.chart_classes = self.build_analytics_tab(classes)
        self.tree_subjects, self.chart_subjects = self.build_analytics_tab(subjects)
        self.tree_profs, self.chart_profs = self.build_analytics_tab(profs)
        self.build_errors_tab(errors)

    # ------------------------------ Dashboard ------------------------------
    def make_card(self, parent, caption, column, color):
        card = tk.Frame(parent, bg=CARD, highlightbackground="#DDE3EA", highlightthickness=1)
        card.grid(row=0, column=column, sticky="nsew", padx=5)
        value = tk.Label(card, text="-", bg=CARD, fg=color, font=(FONT, 24, "bold"))
        value.pack(padx=18, pady=(8, 0))
        tk.Label(card, text=caption, bg=CARD, fg=MUTED, font=(FONT, 9)).pack(pady=(0, 8))
        return value

    def build_dashboard(self, parent):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=6, pady=(10, 4))
        for i in range(4):
            row.columnconfigure(i, weight=1, uniform="cards")
        self.card_students = self.make_card(row, self.t("card_students"), 0, PRIMARY)
        self.card_average = self.make_card(row, self.t("card_average"), 1, ACCENT)
        self.card_pass = self.make_card(row, self.t("card_pass_rate"), 2, GOOD)
        self.card_errors = self.make_card(row, self.t("card_errors"), 3, BAD)

        tk.Label(parent, textvariable=self.detail_var, bg=BG, fg=TEXT, font=(FONT, 10),
                 anchor="w", justify="left").pack(fill="x", padx=10, pady=(2, 2))

        grid = tk.Frame(parent, bg=BG)
        grid.pack(fill="both", expand=True, padx=4, pady=4)
        for c in range(3):
            grid.columnconfigure(c, weight=1, uniform="col")
        for r in range(2):
            grid.rowconfigure(r, weight=1, uniform="row")
        self.chart_donut = ChartCanvas(grid)
        self.chart_donut.grid(row=0, column=0, sticky="nsew", padx=3, pady=3)
        self.chart_grades = ChartCanvas(grid)
        self.chart_grades.grid(row=0, column=1, sticky="nsew", padx=3, pady=3)
        self.chart_class_pf = ChartCanvas(grid)
        self.chart_class_pf.grid(row=0, column=2, sticky="nsew", padx=3, pady=3)
        self.chart_dash_subjects = ChartCanvas(grid)
        self.chart_dash_subjects.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=3, pady=3)

    # ------------------------------ Tables ------------------------------
    def make_tree(self, parent):
        frame = tk.Frame(parent, bg=BG)
        tree = ttk.Treeview(frame, show="headings")
        ys = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        xs = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        tree.tag_configure("even", background="#FFFFFF")
        tree.tag_configure("odd", background="#F2F7FC")
        tree.tag_configure("fail", background="#FDEDEC", foreground=BAD)
        return frame, tree

    def build_results_tab(self, parent):
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", padx=4, pady=(10, 6))
        tk.Label(bar, text=self.t("lbl_search"), bg=BG, fg=TEXT, font=(FONT, 11)).pack(side="left")
        ttk.Entry(bar, textvariable=self.search_var, width=26, font=(FONT, 11)).pack(side="left", padx=6)
        tk.Label(bar, text=self.t("lbl_status"), bg=BG, fg=TEXT, font=(FONT, 11)).pack(side="left", padx=(16, 6))
        self.status_combo = ttk.Combobox(
            bar, state="readonly", width=10, font=(FONT, 11),
            values=[self.t("status_all"), self.t("st_pass"), self.t("st_fail")])
        self.status_combo.current(self.status_idx)
        self.status_combo.pack(side="left")
        self.status_combo.bind("<<ComboboxSelected>>", self.on_status_change)

        frame, self.tree_results = self.make_tree(parent)
        frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    def build_analytics_tab(self, parent):
        """Upar table, neeche graph (beech ki lakeer kheench kar size badal sakte hain)."""
        paned = ttk.PanedWindow(parent, orient="vertical")
        paned.pack(fill="both", expand=True, padx=2, pady=6)
        top = tk.Frame(paned, bg=BG)
        bottom = tk.Frame(paned, bg=BG)
        paned.add(top, weight=1)
        paned.add(bottom, weight=1)
        frame, tree = self.make_tree(top)
        frame.pack(fill="both", expand=True)
        chart = ChartCanvas(bottom)
        chart.pack(fill="both", expand=True, pady=(6, 0))
        return tree, chart

    def build_errors_tab(self, parent):
        self.errors_hint = tk.Label(parent, text=self.t("errors_hint"), bg=BG, fg=BAD,
                                    font=(FONT, 10, "bold"), anchor="w")
        self.errors_hint.pack(fill="x", padx=6, pady=(10, 4))
        box = tk.Frame(parent, bg=BG)
        box.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.error_text = tk.Text(box, bg="#FFF5F5", fg=BAD, font=("Consolas", 10),
                                  relief="flat", padx=10, pady=8, state="disabled", wrap="word")
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.error_text.yview)
        self.error_text.configure(yscrollcommand=scroll.set)
        self.error_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    # ============================ Table bharna ============================
    def fill_tree(self, tree, headers, rows, fail_flags=None, left_cols=()):
        tree.delete(*tree.get_children())
        keys = [str(i) for i in range(len(headers))]
        tree["columns"] = keys
        for i, (key, head) in enumerate(zip(keys, headers)):
            longest = max([len(str(head))] + [len(str(r[i])) for r in rows[:150]])
            width = min(max(70, longest * 9 + 24), 340)
            tree.heading(key, text=head, command=lambda k=key, t=tree: self.sort_tree(t, k))
            tree.column(key, width=width, anchor="w" if i in left_cols else "center")
        for n, row in enumerate(rows):
            if fail_flags and fail_flags[n]:
                tag = "fail"
            else:
                tag = "odd" if n % 2 else "even"
            tree.insert("", "end", values=row, tags=(tag,))

    def sort_tree(self, tree, column):
        items = [(tree.set(i, column), i) for i in tree.get_children("")]

        def key(pair):
            try:
                return (0, float(pair[0]), "")
            except ValueError:
                return (1, 0.0, pair[0].lower())

        reverse = self._sort_rev.get((str(tree), column), False)
        items.sort(key=key, reverse=reverse)
        for position, (_, iid) in enumerate(items):
            tree.move(iid, "", position)
            if "fail" not in tree.item(iid, "tags"):
                tree.item(iid, tags=("odd" if position % 2 else "even",))
        self._sort_rev[(str(tree), column)] = not reverse

    def fill_results(self):
        if not self.analysis:
            return
        headers, rows, flags = rt.results_table(
            self.lang, self.analysis, self.class_filter,
            self.search_var.get().strip(), self.status_idx)
        self.fill_tree(self.tree_results, headers, rows, flags, left_cols=(1, 3))

    # ============================ Sab kuch refresh ============================
    def refresh_views(self):
        a = self.analysis
        s = a["summary"] if a else None
        no_data = self.t("no_data")

        # ---- cards + detail ----
        self.card_students.config(text=str(s["students"]) if s else "-")
        self.card_average.config(text=str(s["average"]) if s else "-")
        self.card_pass.config(text=f"{s['pass_rate']:g}%" if s else "-")
        n_errors = len(self.dataset["errors"]) if self.dataset else 0
        self.card_errors.config(text=str(n_errors) if self.dataset else "-")
        if s:
            self.detail_var.set(self.t(
                "top_line", name=s["top"]["name"], avg=s["top"]["average"],
                low=s["lowest"]["name"], lowavg=s["lowest"]["average"],
                secs=f"{self.elapsed:.2f}"))
        else:
            self.detail_var.set(self.t("welcome_text"))
        if self.path and self.dataset:
            self.status.set(self.t("status_file", path=self.path,
                                   rows=self.dataset["rows_read"], secs=f"{self.elapsed:.2f}"))

        # ---- graphs ----
        classes = a["classes"] if a else []
        subjects = a["subjects"] if a else []
        profs = a["professors"] if a else []
        pass_label, fail_label = self.t("st_pass"), self.t("st_fail")

        donut_parts = [(pass_label, s["pass"], charts.PASS_COLOR),
                       (fail_label, s["fail"], charts.FAIL_COLOR)] if s else []
        center = f"{s['pass_rate']:g}%" if s else ""
        self.chart_donut.set_painter(lambda c, w, h: charts.draw_donut(
            c, w, h, self.t("ch_pass_fail"), donut_parts, center, no_data))

        grade_values = [s["grade_counts"][g] for g in GRADES] if s else []
        self.chart_grades.set_painter(lambda c, w, h: charts.draw_bars(
            c, w, h, self.t("ch_grades"), list(GRADES) if s else [], grade_values,
            colors=[charts.GRADE_COLORS[g] for g in GRADES], empty_text=no_data))

        class_names = [c["class"] for c in classes]
        stacked = [(pass_label, [c["pass"] for c in classes], charts.PASS_COLOR),
                   (fail_label, [c["fail"] for c in classes], charts.FAIL_COLOR)]
        self.chart_class_pf.set_painter(lambda c, w, h: charts.draw_stacked(
            c, w, h, self.t("ch_class_pf"), class_names, stacked, no_data))

        subject_names = [x["subject"] for x in subjects]
        subject_avgs = [x["average"] for x in subjects]
        painter_subjects = lambda c, w, h: charts.draw_bars(
            c, w, h, self.t("ch_subject_avg"), subject_names, subject_avgs,
            max_value=100, empty_text=no_data)
        self.chart_dash_subjects.set_painter(painter_subjects)
        self.chart_subjects.set_painter(painter_subjects)

        class_avgs = [c["average"] for c in classes]
        self.chart_classes.set_painter(lambda c, w, h: charts.draw_bars(
            c, w, h, self.t("ch_class_avg"), class_names, class_avgs,
            max_value=100, colors=charts.PALETTE, empty_text=no_data))

        prof_names = [p["professor"] for p in profs]
        prof_rates = [p["pass_rate"] for p in profs]
        self.chart_profs.set_painter(lambda c, w, h: charts.draw_bars(
            c, w, h, self.t("ch_prof_pass"), prof_names, prof_rates, max_value=100,
            fmt=lambda v: f"{v:g}%", colors=charts.PALETTE, empty_text=no_data))

        # ---- tables ----
        if a:
            self.fill_results()
            h, r = rt.classes_table(self.lang, a)
            self.fill_tree(self.tree_classes, h, r, left_cols=(0, 8))
            h, r = rt.subjects_table(self.lang, a)
            self.fill_tree(self.tree_subjects, h, r, left_cols=(0, 1, 2))
            h, r = rt.professors_table(self.lang, a)
            self.fill_tree(self.tree_profs, h, r, left_cols=(0, 1, 2))
        else:
            for tree in (self.tree_results, self.tree_classes, self.tree_subjects, self.tree_profs):
                tree.delete(*tree.get_children())

        # ---- errors tab ----
        lines = rt.error_lines(self.lang, self.dataset) if self.dataset else []
        self.error_text.config(state="normal")
        self.error_text.delete("1.0", "end")
        self.error_text.insert("end", "\n".join(lines) if lines else
                               (self.t("no_errors") if self.dataset else ""))
        self.error_text.config(state="disabled")
        self.errors_hint.config(text=self.t("errors_hint") if lines else "")
        tab_name = self.t("tab_errors") + (f" ({len(lines)})" if lines else "")
        self.nb.tab(self.errors_tab, text=tab_name)

    # ============================ Buttons ka kaam ============================
    def populate_class_combo(self):
        names = [self.t("all_classes")] + self.dataset["classes"]
        self.class_combo.config(values=names)
        if self.class_filter in self.dataset["classes"]:
            self.class_combo.current(names.index(self.class_filter))
        else:
            self.class_filter = None
            self.class_combo.current(0)

    def on_class_change(self, _event=None):
        if not self.dataset:
            return
        index = self.class_combo.current()
        self.class_filter = None if index <= 0 else self.dataset["classes"][index - 1]
        self.recompute()

    def on_status_change(self, _event=None):
        self.status_idx = self.status_combo.current()
        self.fill_results()

    def on_language_change(self, _event=None):
        self.lang = LANGUAGES[self.lang_combo.current()][0]
        save_language(self.lang)
        self.after(20, self.build_ui)      # thori der baad, taake combobox khud na toote

    def open_file(self):
        patterns = tuple("*" + ext for ext in SUPPORTED)
        path = filedialog.askopenfilename(
            title=self.t("dlg_open_title"),
            filetypes=[(self.t("ft_supported"), patterns), (self.t("ft_all"), "*.*")])
        if not path:
            return
        start = time.perf_counter()
        try:
            table = read_table(path)
        except FileLoadError as e:
            messagebox.showerror(self.t("title_error"), self.t("ferr_" + e.code, detail=e.detail))
            return
        dataset = load_dataset(table)
        if dataset["fatal"]:
            key = "ferr_empty" if dataset["fatal"] == "empty" else "ferr_no_columns"
            messagebox.showerror(self.t("title_error"), self.t(key))
            return
        self.dataset, self.path, self.class_filter = dataset, path, None
        self.populate_class_combo()
        self.recompute(started=start)

    def parse_pass_mark(self):
        try:
            value = float(self.pass_var.get())
            if 0 <= value <= 100:
                return value
        except ValueError:
            pass
        messagebox.showerror(self.t("title_error"), self.t("msg_bad_pass"))
        return None

    def recompute(self, started=None):
        if not self.dataset:
            messagebox.showinfo(self.t("title_info"), self.t("msg_open_first"))
            return
        pass_mark = self.parse_pass_mark()
        if pass_mark is None:
            return
        start = started if started is not None else time.perf_counter()
        self.analysis = analyse(self.dataset, pass_mark, self.class_filter)
        self.elapsed = time.perf_counter() - start
        self.refresh_views()
        if not self.analysis["summary"]:
            messagebox.showinfo(self.t("title_info"), self.t("msg_no_valid"))

    def save_report(self):
        if not self.analysis or not self.analysis["summary"]:
            messagebox.showinfo(self.t("title_info"), self.t("msg_nothing_save"))
            return
        path = filedialog.asksaveasfilename(
            title=self.t("dlg_save_title"), defaultextension=".xlsx",
            initialfile="exam_report.xlsx",
            filetypes=[(self.t("ft_excel"), "*.xlsx"), (self.t("ft_csv"), "*.csv")])
        if not path:
            return
        try:
            sheets = rt.export_sheets(self.lang, self.analysis, self.dataset, self.class_filter)
            exporter.save_tables(path, sheets)
        except Exception as e:
            messagebox.showerror(self.t("title_error"), self.t("msg_save_failed", detail=str(e)))
            return
        messagebox.showinfo(self.t("title_saved"), self.t("msg_saved", path=path))


if __name__ == "__main__":
    ResultApp().mainloop()
