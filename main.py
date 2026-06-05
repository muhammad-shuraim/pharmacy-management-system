"""
Pharmacy Management System
Dashboard = Live Inventory Search + Quick Billing side-by-side.
• Type medicine name → live filter inventory → arrow keys to select → Enter to add to bill
• Bills saved to database with date/time/customer
• Bill History page (today's bills with detail drill-down)
"""

# ─────────────────────────────────────────────────────────────────
# ERROR LOGGING  — saves all errors to error_log.txt automatically
# ─────────────────────────────────────────────────────────────────
import logging
import sys
import os
import traceback as _traceback
from datetime import datetime as _datetime

# Setup log file in same folder as the .exe / main.py
_log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error_log.txt")

logging.basicConfig(
    filename=_log_path,
    level=logging.ERROR,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)

def _handle_exception(exc_type, exc_value, exc_tb):
    """Catch ALL unhandled exceptions and write to error_log.txt"""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return
    logging.error("UNHANDLED EXCEPTION", exc_info=(exc_type, exc_value, exc_tb))

sys.excepthook = _handle_exception

# Log every startup
logging.info(f"Software started at {_datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# ─────────────────────────────────────────────────────────────────
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, date
import csv, os, shutil, threading

from db import (
    create_table, record_daily_snapshot,
    get_summary_data, get_period_comparison,
    get_inventory_value, get_profit_report, get_profit_summary,
    add_medicine, get_medicines, delete_medicine, update_medicine,
    search_medicine, get_medicine_by_name, get_medicine_by_id,
    get_stats, get_low_stock, get_expired, update_stock,
    get_daily_stats_range,
    save_bill, get_bills, get_bill_items,
    add_supplier, get_suppliers, get_supplier_by_id,
    update_supplier, delete_supplier,
    add_payment, get_payments, delete_payment, get_supplier_total_paid,
)

# ── Theme ───────────────────────────────────────────────────────────
SIDEBAR     = "#1e293b"
SIDEBAR_ACT = "#0ea5e9"
PANEL       = "#ffffff"
CARD_BG     = "#f8fafc"
CARD_BORDER = "#e2e8f0"
INPUT_BG    = "#f1f5f9"
INPUT_BD    = "#cbd5e1"
INPUT_FOCUS = "#0ea5e9"

ACCENT  = "#0ea5e9"
SUCCESS = "#16a34a"
DANGER  = "#dc2626"
WARNING = "#d97706"
PURPLE  = "#7c3aed"
TEAL    = "#0d9488"
ORANGE  = "#ea580c"
GRAY    = "#64748b"

TEXT_DARK  = "#0f172a"
TEXT_MID   = "#475569"
TEXT_LIGHT = "#94a3b8"
WHITE      = "#ffffff"
NAV_TEXT   = "#cbd5e1"

F_TITLE  = ("Segoe UI", 19, "bold")
F_HEAD   = ("Segoe UI", 11, "bold")
F_BODY   = ("Segoe UI", 11)
F_SMALL  = ("Segoe UI", 9)
F_BTN    = ("Segoe UI", 10, "bold")
F_STAT   = ("Segoe UI", 22, "bold")
F_NAV    = ("Segoe UI", 11, "bold")
F_MONO   = ("Courier New", 10)

LOW_STOCK_THRESHOLD = 10


# ── Widget helpers ──────────────────────────────────────────────────
def mbtn(parent, text, color, cmd=None, width=14, fg=WHITE):
    return tk.Button(parent, text=text, bg=color, fg=fg,
                     font=F_BTN, relief=tk.FLAT, cursor="hand2",
                     activebackground=color, activeforeground=fg,
                     padx=8, pady=5, width=width, command=cmd)


def mentry(parent, width=22, **kw):
    return tk.Entry(parent, width=width, font=F_BODY,
                    bg=INPUT_BG, fg=TEXT_DARK, insertbackground=TEXT_DARK,
                    relief=tk.FLAT, bd=0, highlightthickness=1,
                    highlightbackground=INPUT_BD, highlightcolor=INPUT_FOCUS, **kw)


def sep(parent, bg=CARD_BORDER):
    tk.Frame(parent, bg=bg, height=1).pack(fill=tk.X, padx=16, pady=6)


# ── App ─────────────────────────────────────────────────────────────
class PharmacyApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Pharmacy Management System")
        self.root.geometry("1440x860")
        self.root.minsize(1200, 700)
        self.root.config(bg=SIDEBAR)

        create_table()

        self.selected_id     = None
        self.sup_selected_id = None
        self.qb_items        = []       # current bill items
        self.current_page    = None

        self._build_style()
        self._build_sidebar()
        self._build_main()
        self._show_page("Dashboard")

        # Run backup + reminder check after window loads
        self.root.after(2000, self._startup_tasks)
        self.root.after(3000, self._graph_auto_refresh)

    # ── Styles ─────────────────────────────────────────────────────
    def _build_style(self):
        s = ttk.Style(); s.theme_use("clam")
        s.configure("W.Treeview",
            background=WHITE, foreground=TEXT_DARK,
            fieldbackground=WHITE, rowheight=30,
            font=F_BODY, borderwidth=0)
        s.configure("W.Treeview.Heading",
            background="#1e293b", foreground=WHITE,
            font=F_HEAD, relief="raised", padding=(8, 7),
            borderwidth=1)
        s.map("W.Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", WHITE)])
        # Column separator lines
        s.configure("W.Treeview",
            show="headings tree",
            rowheight=28)
        s.configure("Custom.TCombobox",
            fieldbackground=INPUT_BG, background=INPUT_BG,
            foreground=TEXT_DARK, arrowcolor=ACCENT,
            selectbackground=INPUT_BG, selectforeground=TEXT_DARK)
        s.configure("Vertical.TScrollbar",
            background=CARD_BG, troughcolor=PANEL, arrowcolor=TEXT_MID)
        s.configure("Horizontal.TScrollbar",
            background=CARD_BG, troughcolor=PANEL, arrowcolor=TEXT_MID)

    # ── Sidebar ────────────────────────────────────────────────────
    def _build_sidebar(self):
        sb = tk.Frame(self.root, bg=SIDEBAR, width=215)
        sb.pack(side=tk.LEFT, fill=tk.Y)
        sb.pack_propagate(False)

        lf = tk.Frame(sb, bg=SIDEBAR, pady=16)
        lf.pack(fill=tk.X)
        tk.Label(lf, text="⚕", font=("Segoe UI", 24), bg=SIDEBAR, fg=ACCENT).pack()
        tk.Label(lf, text="PHARMACY", font=("Segoe UI", 12, "bold"),
                 bg=SIDEBAR, fg=WHITE).pack()
        tk.Label(lf, text="Management System", font=F_SMALL,
                 bg=SIDEBAR, fg=NAV_TEXT).pack()

        tk.Frame(sb, bg="#334155", height=1).pack(fill=tk.X, padx=16, pady=4)

        self.nav_btns = {}
        for page, icon in [("Dashboard", "🏠"), ("Medicines", "💊"),
                            ("Bill History", "📋"), ("Reports", "📊"),
                            ("Suppliers", "🏭")]:
            self.nav_btns[page] = self._nav_btn(sb, page, icon)

        tk.Frame(sb, bg="#334155", height=1).pack(fill=tk.X, padx=16, pady=4)

        # Summary section label
        tk.Label(sb, text="  SUMMARIES", font=("Segoe UI", 8, "bold"),
                 bg=SIDEBAR, fg="#64748b").pack(anchor="w", padx=16, pady=(4,2))

        for page, icon in [("Daily",   "📅"),
                            ("Weekly",  "📆"),
                            ("Monthly", "🏆")]:
            self.nav_btns[page] = self._nav_btn(sb, page, icon)

        tk.Frame(sb, bg="#334155", height=1).pack(fill=tk.X, padx=16, pady=4)
        mbtn(sb, "✕  Exit", DANGER, self._exit_with_summary, width=18).pack(
            padx=14, pady=6, fill=tk.X)

        self.clock_lbl = tk.Label(sb, text="", font=F_SMALL, bg=SIDEBAR, fg=NAV_TEXT)
        self.clock_lbl.pack(side=tk.BOTTOM, pady=10)
        self._tick()

    def _nav_btn(self, parent, page, icon):
        f = tk.Frame(parent, bg=SIDEBAR, cursor="hand2")
        f.pack(fill=tk.X, padx=8, pady=1)
        lbl = tk.Label(f, text=f"  {icon}  {page}", font=F_NAV,
                       bg=SIDEBAR, fg=NAV_TEXT, anchor="w", pady=9, padx=8)
        lbl.pack(fill=tk.X)
        def hi(_):
            if self.current_page != page: lbl.config(bg="#334155", fg=WHITE)
        def ho(_):
            if self.current_page != page: lbl.config(bg=SIDEBAR, fg=NAV_TEXT)
        for w in (f, lbl):
            w.bind("<Enter>", hi); w.bind("<Leave>", ho)
            w.bind("<Button-1>", lambda e, p=page: self._show_page(p))
        return (f, lbl)

    def _tick(self):
        self.clock_lbl.config(text=datetime.now().strftime("%a %d %b\n%I:%M %p"))
        self.root.after(30000, self._tick)

    # ── Page container ─────────────────────────────────────────────
    def _build_main(self):
        self.main = tk.Frame(self.root, bg=PANEL)
        self.main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.main.grid_rowconfigure(0, weight=1)
        self.main.grid_columnconfigure(0, weight=1)

        self.pages = {}
        for page, builder in [
            ("Dashboard",    self._build_dashboard),
            ("Medicines",    self._build_medicines),
            ("Bill History", self._build_bill_history),
            ("Reports",      self._build_reports),
            ("Suppliers",    self._build_suppliers),
            ("Daily",        self._build_daily),
            ("Weekly",       self._build_weekly),
            ("Monthly",      self._build_monthly),
        ]:
            fr = tk.Frame(self.main, bg=PANEL)
            fr.grid(row=0, column=0, sticky="nsew")
            self.pages[page] = fr
            builder(fr)

    def _show_page(self, page):
        self.current_page = page
        for name, (f, lbl) in self.nav_btns.items():
            lbl.config(bg=ACCENT if name == page else SIDEBAR,
                       fg=SIDEBAR if name == page else NAV_TEXT)
        self.pages[page].tkraise()
        if page == "Dashboard":
            self._dash_refresh()
            # Show bills_today graph by default
            if not self._active_graph_key:
                self._card_hover("bills_today", TEAL)
        elif page == "Medicines":    self._med_display()
        elif page == "Bill History": self._bh_load()
        elif page == "Reports":      self._rep_refresh()
        elif page == "Suppliers":    self._sup_display()
        elif page == "Daily":        self._sum_refresh("Daily")
        elif page == "Weekly":       self._sum_refresh("Weekly")
        elif page == "Monthly":      self._sum_refresh("Monthly")

    # ════════════════════════════════════════════════════════════════
    # DASHBOARD  — Search → Inventory → Bill  (one clean flow)
    # ════════════════════════════════════════════════════════════════
    def _build_dashboard(self, p):
        p.config(bg=PANEL)
        p.rowconfigure(3, weight=1)
        p.columnconfigure(0, weight=1)

        # ── Header ───────────────────────────────────────────────
        hdr = tk.Frame(p, bg=PANEL)
        hdr.pack(fill=tk.X, padx=24, pady=(14, 0))
        tk.Label(hdr, text="Dashboard", font=F_TITLE,
                 bg=PANEL, fg=TEXT_DARK).pack(side=tk.LEFT)
        self.dash_date_lbl = tk.Label(
            hdr, text=date.today().strftime("%A, %d %B %Y"),
            font=F_BODY, bg=PANEL, fg=TEXT_MID)
        self.dash_date_lbl.pack(side=tk.RIGHT, pady=4)
        tk.Frame(p, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=24, pady=(6,0))

        # ── Stat cards ───────────────────────────────────────────
        cr = tk.Frame(p, bg=PANEL)
        cr.pack(fill=tk.X, padx=24, pady=(8, 0))

        self.stat_w       = {}
        self._graph_popups = {}
        self._active_card  = None

        card_cfg = [
            ("total",        "💊 Medicines",    ACCENT,  "Total medicines in stock"),
            ("low_stock",    "⚠ Low Stock",     DANGER,  "Items with stock ≤ 10"),
            ("expired",      "🗓 Expired",       ORANGE,  "Past expiry date"),
            ("bills_today",  "🧾 Bills Today",   TEAL,    "Bills created today"),
            ("sales_today",  "💰 Sales Today",   SUCCESS, "Revenue today (Rs)"),
        ]

        for i, (key, lbl_t, color, tip) in enumerate(card_cfg):
            card = tk.Frame(cr, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER,
                            cursor="hand2")
            card.grid(row=0, column=i, sticky="nsew", padx=4, ipady=4)
            cr.columnconfigure(i, weight=1)

            tk.Frame(card, bg=color, height=3).pack(fill=tk.X)
            tk.Label(card, text=lbl_t, font=F_SMALL,
                     bg=CARD_BG, fg=TEXT_MID).pack(anchor="w", padx=10, pady=(6,0))
            val_lbl = tk.Label(card, text="—", font=F_STAT,
                               bg=CARD_BG, fg=color)
            val_lbl.pack(anchor="w", padx=10, pady=(2,6))

            self.stat_w[key] = val_lbl

            for w in (card, val_lbl):
                w.bind("<Enter>", lambda e, k=key, c=color: self._card_hover(k, c))

        # ── Graph area (below cards, above body) ─────────────────
        self.graph_frame = tk.Frame(p, bg=CARD_BG,
                                    highlightthickness=1, highlightbackground=CARD_BORDER)
        self.graph_frame.pack(fill=tk.X, padx=24, pady=(4, 4))

        # Title row inside graph frame
        self.graph_title = tk.Label(
            self.graph_frame,
            text="  Hover a card above to see chart",
            font=F_HEAD, bg=CARD_BG, fg=TEXT_MID)
        self.graph_title.pack(anchor="w", padx=8, pady=(6, 0))

        self.graph_canvas = tk.Canvas(
            self.graph_frame, bg=CARD_BG, bd=0,
            highlightthickness=0, height=110)
        self.graph_canvas.pack(fill=tk.X, padx=8, pady=(2, 8))

        # ── Body: LEFT inventory | RIGHT billing ─────────────────
        body = tk.Frame(p, bg=PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 8))
        body.columnconfigure(0, weight=55)
        body.columnconfigure(1, weight=45)
        body.rowconfigure(0, weight=1)

        # ══ LEFT — Search + Inventory ═════════════════════════════
        left = tk.Frame(body, bg=PANEL)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        sbar = tk.Frame(left, bg=CARD_BG,
                        highlightthickness=1, highlightbackground=CARD_BORDER)
        sbar.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        sbar.columnconfigure(1, weight=1)

        tk.Label(sbar, text="🔍", font=("Segoe UI", 13),
                 bg=CARD_BG, fg=ACCENT).grid(row=0, column=0, padx=(10,4), pady=8)

        self.dash_search_var = tk.StringVar()
        self.dash_search_var.trace_add("write", lambda *_: self._dash_search_changed())
        self.dash_search_entry = tk.Entry(
            sbar, textvariable=self.dash_search_var,
            font=F_BODY, bg=INPUT_BG, fg=TEXT_DARK,
            insertbackground=TEXT_DARK, relief=tk.FLAT, bd=0,
            highlightthickness=1, highlightbackground=INPUT_BD,
            highlightcolor=INPUT_FOCUS)
        self.dash_search_entry.grid(row=0, column=1, sticky="ew",
                                     ipady=5, pady=8, padx=4)
        self.dash_search_entry.bind("<Down>",   self._inv_focus_tree)
        self.dash_search_entry.bind("<Return>", self._inv_enter_pressed)
        self.dash_search_entry.bind("<Escape>", lambda _: self.dash_search_var.set(""))

        self.inv_count_lbl = tk.Label(sbar, text="", font=F_SMALL,
                                       bg=CARD_BG, fg=TEXT_MID)
        self.inv_count_lbl.grid(row=0, column=2, padx=4)
        tk.Label(sbar, text="↓/Enter", font=F_SMALL,
                 bg=CARD_BG, fg=TEXT_LIGHT).grid(row=0, column=3, padx=2)
        mbtn(sbar, "✖", GRAY, lambda: self.dash_search_var.set(""), width=3
             ).grid(row=0, column=4, padx=(2, 8), pady=6)

        inv_card = tk.Frame(left, bg=PANEL,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
        inv_card.grid(row=1, column=0, sticky="nsew")
        inv_card.rowconfigure(0, weight=1)
        inv_card.columnconfigure(0, weight=1)

        self.inv_tree, inv_outer = self._make_tree(
            inv_card,
            ("ID", "Name", "Category", "Price", "Stock", "Expiry"), height=16)
        inv_outer.pack(fill=tk.BOTH, expand=True)
        self.inv_tree.column("ID",       width=42,  stretch=False)
        self.inv_tree.column("Name",     width=180)
        self.inv_tree.column("Category", width=88)
        self.inv_tree.column("Price",    width=72)
        self.inv_tree.column("Stock",    width=54)
        self.inv_tree.column("Expiry",   width=90)
        self.inv_tree.tag_configure("odd",     background="#f8fafc")
        self.inv_tree.tag_configure("even",    background="#ffffff")
        self.inv_tree.tag_configure("low",     background="#fff1f2", foreground=DANGER)
        self.inv_tree.tag_configure("expired", background="#fff7ed", foreground=ORANGE)
        self.inv_tree.tag_configure("outof",   background="#f1f5f9", foreground="#94a3b8")
        self.inv_tree.bind("<Return>",           self._inv_row_to_bill)
        self.inv_tree.bind("<Double-Button-1>",  self._inv_row_to_bill)
        self.inv_tree.bind("<Up>",               self._inv_up_to_search)
        self.inv_tree.bind("<ButtonRelease-1>",  self._inv_single_click)

        # ══ RIGHT — Quick Bill ════════════════════════════════════
        right = tk.Frame(body, bg=PANEL)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(4, weight=1)
        right.columnconfigure(0, weight=1)

        bill_hdr = tk.Frame(right, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
        bill_hdr.grid(row=0, column=0, sticky="ew", pady=(0, 3))
        bill_hdr.columnconfigure(2, weight=1)
        tk.Label(bill_hdr, text="🧾  Quick Bill",
                 font=F_HEAD, bg=CARD_BG, fg=TEAL).grid(
                 row=0, column=0, padx=(12, 8), pady=9)
        tk.Label(bill_hdr, text="Customer:",
                 font=F_SMALL, bg=CARD_BG, fg=TEXT_MID).grid(
                 row=0, column=1, padx=(4, 4))
        self.qb_customer = mentry(bill_hdr, width=16)
        self.qb_customer.grid(row=0, column=2, sticky="ew",
                               padx=(0, 10), ipady=4, pady=8)

        sel_row = tk.Frame(right, bg=CARD_BG,
                           highlightthickness=1, highlightbackground=CARD_BORDER)
        sel_row.grid(row=1, column=0, sticky="ew", pady=(0, 3))
        sel_row.columnconfigure(1, weight=1)
        tk.Label(sel_row, text="Selected:", font=F_SMALL,
                 bg=CARD_BG, fg=TEXT_MID).grid(row=0, column=0, padx=(10, 4), pady=7)
        self.qb_selected_lbl = tk.Label(
            sel_row, text="← search & double-click or press Enter",
            font=F_BODY, bg=CARD_BG, fg=TEXT_LIGHT, anchor="w")
        self.qb_selected_lbl.grid(row=0, column=1, sticky="ew", padx=(0, 10))

        qty_row = tk.Frame(right, bg=CARD_BG,
                           highlightthickness=1, highlightbackground=CARD_BORDER)
        qty_row.grid(row=2, column=0, sticky="ew", pady=(0, 3))
        tk.Label(qty_row, text="Qty:", font=F_SMALL,
                 bg=CARD_BG, fg=TEXT_MID).pack(side=tk.LEFT, padx=(10, 3), pady=8)
        self.qb_qty = mentry(qty_row, width=5)
        self.qb_qty.insert(0, "1")
        self.qb_qty.pack(side=tk.LEFT, ipady=5)
        self.qb_qty.bind("<Return>", lambda _: self._qb_confirm_add())
        tk.Label(qty_row, text="Disc%:", font=F_SMALL,
                 bg=CARD_BG, fg=TEXT_MID).pack(side=tk.LEFT, padx=(10, 3))
        self.qb_disc = mentry(qty_row, width=4)
        self.qb_disc.insert(0, "0")
        self.qb_disc.pack(side=tk.LEFT, ipady=5)
        self.qb_disc.bind("<Return>", lambda _: self._qb_confirm_add())
        mbtn(qty_row, "➕ Add to Bill", TEAL,
             self._qb_confirm_add, width=14).pack(
             side=tk.LEFT, padx=(12, 8), pady=6)
        self._qb_pending_med = None

        bill_tbl_frame = tk.Frame(right, bg=PANEL,
                                   highlightthickness=1, highlightbackground=CARD_BORDER)
        bill_tbl_frame.grid(row=4, column=0, sticky="nsew", pady=(0, 3))
        self.qb_tree, qb_outer = self._make_tree(
            bill_tbl_frame,
            ("Medicine", "Qty", "Unit Rs", "Disc%", "Total Rs"), height=12)
        qb_outer.pack(fill=tk.BOTH, expand=True)
        self.qb_tree.column("Medicine",  width=175)
        self.qb_tree.column("Qty",       width=40)
        self.qb_tree.column("Unit Rs",   width=75)
        self.qb_tree.column("Disc%",     width=45)
        self.qb_tree.column("Total Rs",  width=80)

        ftr = tk.Frame(right, bg=CARD_BG,
                       highlightthickness=1, highlightbackground=CARD_BORDER)
        ftr.grid(row=5, column=0, sticky="ew")
        ftr.columnconfigure(0, weight=1)
        self.qb_total_lbl = tk.Label(
            ftr, text="Total:  Rs 0.00",
            font=("Segoe UI", 13, "bold"), bg=CARD_BG, fg=SUCCESS)
        self.qb_total_lbl.pack(side=tk.LEFT, padx=12, pady=7)
        mbtn(ftr, "🗑 Remove",  WARNING, self._qb_remove,  width=9).pack(side=tk.LEFT, padx=2)
        mbtn(ftr, "🖨 Receipt", PURPLE,  self._qb_receipt, width=9).pack(side=tk.LEFT, padx=2)
        mbtn(ftr, "✖ New Bill", DANGER,  self._qb_clear,   width=9).pack(side=tk.LEFT, padx=2)

    # ── Graph helpers ─────────────────────────────────────────────

    # Key of whichever card is currently active
    _active_graph_key   = None
    _active_graph_color = None

    def _card_hover(self, key, color):
        """Called when mouse enters a stat card. Draws bar chart and schedules auto-refresh."""
        self._active_graph_key   = key
        self._active_graph_color = color
        self._draw_graph(key, color)

    def _draw_graph(self, key, color):
        """Draw bar chart for `key` using REAL database data."""
        from datetime import date as _date, timedelta

        today  = _date.today()
        labels = []
        values = []

        # ── Fetch REAL data from DB ────────────────────────────────
        if key == "bills_today":
            for i in range(6, -1, -1):
                d     = (today - timedelta(days=i)).strftime("%Y-%m-%d")
                count = len(get_bills(d))
                values.append(count)
                labels.append((today - timedelta(days=i)).strftime("%a\n%d"))

        elif key == "sales_today":
            for i in range(6, -1, -1):
                d     = (today - timedelta(days=i)).strftime("%Y-%m-%d")
                bills = get_bills(d)
                total = round(sum(b[4] for b in bills), 2)
                values.append(total)
                labels.append((today - timedelta(days=i)).strftime("%a\n%d"))

        elif key in ("total", "low_stock", "expired"):
            # Real data from daily_stats table
            snap = get_daily_stats_range(7)
            col  = {"total": 2, "low_stock": 3, "expired": 4}[key]
            for row in snap:
                labels.append(row[1])          # "Mon\n19"
                values.append(row[col])

        else:
            values = [0] * 7
            labels = [(today - timedelta(days=i)).strftime("%a\n%d")
                      for i in range(6, -1, -1)]

        # ── Update graph title ─────────────────────────────────────
        titles = {
            "total":       "💊 Total Medicines — Last 7 Days",
            "low_stock":   "⚠ Low Stock Items — Last 7 Days",
            "expired":     "🗓 Expired Medicines — Last 7 Days",
            "bills_today": "🧾 Daily Bills — Last 7 Days",
            "sales_today": "💰 Daily Sales (Rs) — Last 7 Days",
        }
        self.graph_title.config(text=f"  {titles.get(key, '')}", fg=color)

        # ── Draw bar chart on canvas ───────────────────────────────
        cv = self.graph_canvas
        cv.delete("all")
        cv.update_idletasks()

        W      = max(cv.winfo_width(), 500)
        H      = 110
        pad_l  = 56
        pad_r  = 12
        pad_t  = 12
        pad_b  = 32
        n      = len(values)
        ch     = H - pad_t - pad_b
        cw     = W - pad_l - pad_r
        max_v  = max(values) if any(v > 0 for v in values) else 1
        bar_gap = 8
        bar_w   = max(8, cw // n - bar_gap)
        light   = self._lighten(color)

        # Y-axis grid + labels (5 ticks)
        for tick in range(5):
            yv  = max_v * tick / 4
            yp  = pad_t + ch - int(ch * tick / 4)
            cv.create_line(pad_l, yp, W - pad_r, yp,
                           fill="#e2e8f0", dash=(4, 4))
            fmt = f"{yv:,.0f}" if yv < 1000 else f"{yv/1000:.1f}k"
            cv.create_text(pad_l - 5, yp, text=fmt,
                           font=("Segoe UI", 7), fill=TEXT_MID, anchor="e")

        # Y-axis line
        cv.create_line(pad_l, pad_t, pad_l, pad_t + ch,
                       fill=TEXT_MID, width=1)
        # Baseline
        cv.create_line(pad_l, pad_t + ch, W - pad_r, pad_t + ch,
                       fill=TEXT_MID, width=1)

        # Bars
        for i, (v, lbl) in enumerate(zip(values, labels)):
            slot = cw // n
            x0   = pad_l + i * slot + bar_gap // 2
            x1   = x0 + bar_w
            bh   = max(2, int(ch * v / max_v)) if max_v > 0 else 2
            y0   = pad_t + ch - bh
            y1   = pad_t + ch

            # Shadow
            cv.create_rectangle(x0+2, y0+2, x1+2, y1,
                                 fill="#e2e8f0", outline="")
            # Main bar
            cv.create_rectangle(x0, y0, x1, y1,
                                 fill=color, outline="")
            # Top highlight
            cv.create_rectangle(x0, y0, x1, min(y0+5, y1),
                                 fill=light, outline="")

            # Value label above bar
            disp = f"{v:,.0f}" if v < 10000 else f"{v/1000:.1f}k"
            cv.create_text((x0+x1)//2, y0 - 3,
                           text=disp,
                           font=("Segoe UI", 7, "bold"),
                           fill=color, anchor="s")

            # X-axis day label
            cv.create_text((x0+x1)//2, H - pad_b + 5,
                           text=lbl,
                           font=("Segoe UI", 7),
                           fill=TEXT_MID, anchor="n")

        # "Today" marker on last bar
        i    = n - 1
        slot = cw // n
        tx   = pad_l + i * slot + bar_gap // 2 + bar_w // 2
        cv.create_text(tx, pad_t - 1, text="TODAY",
                       font=("Segoe UI", 6, "bold"),
                       fill=color, anchor="s")

    def _graph_auto_refresh(self):
        """Refresh the active graph every 60 seconds automatically."""
        if (self._active_graph_key
                and self.current_page == "Dashboard"):
            try:
                self._draw_graph(
                    self._active_graph_key,
                    self._active_graph_color)
            except Exception:
                pass
        self.root.after(60000, self._graph_auto_refresh)

    @staticmethod
    def _lighten(hex_color):
        try:
            h = hex_color.lstrip("#")
            r = min(255, int(h[0:2], 16) + 55)
            g = min(255, int(h[2:4], 16) + 55)
            b = min(255, int(h[4:6], 16) + 55)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color

    def _card_leave(self, key):
        pass   # keep graph visible until next hover

    def _dash_refresh(self):
        stats = get_stats()
        self.stat_w["total"].config(text=str(stats["total"]))
        self.stat_w["low_stock"].config(text=str(stats["low_stock"]))
        self.stat_w["expired"].config(text=str(stats["expired"]))
        self.stat_w["bills_today"].config(text=str(stats["bills_today"]))
        self.stat_w["sales_today"].config(text=f"{stats['sales_today']:,.0f}")
        # Profit today
        today_str  = date.today().isoformat()
        self._inv_load(get_medicines())
        # Refresh active graph with latest data
        if self._active_graph_key and self._active_graph_color:
            self._draw_graph(self._active_graph_key, self._active_graph_color)

    def _inv_load(self, rows):
        today = date.today().isoformat()
        for r in self.inv_tree.get_children():
            self.inv_tree.delete(r)
        for idx, row in enumerate(rows):
            if str(row[5]) < today:
                tag = ("expired",)
            elif int(row[4]) == 0:
                tag = ("outof",)
            elif int(row[4]) <= LOW_STOCK_THRESHOLD:
                tag = ("low",)
            else:
                tag = ("even",) if idx % 2 == 0 else ("odd",)
            self.inv_tree.insert("", tk.END, values=row, tags=tag)
        count = len(rows)
        self.inv_count_lbl.config(
            text=f"{count} result{'s' if count != 1 else ''}" if rows else "no results")

    def _dash_search_changed(self):
        """Live filter inventory as user types."""
        q = self.dash_search_var.get().strip()
        rows = search_medicine(q) if q else get_medicines()
        self._inv_load(rows)
        # Auto-highlight first row so user can just press Enter
        children = self.inv_tree.get_children()
        if children:
            self.inv_tree.selection_set(children[0])
            self.inv_tree.see(children[0])

    def _inv_focus_tree(self, event=None):
        """↓ from search box → move focus into inventory list."""
        children = self.inv_tree.get_children()
        if not children:
            return "break"
        if not self.inv_tree.selection():
            self.inv_tree.selection_set(children[0])
        self.inv_tree.focus_set()
        sel = self.inv_tree.selection()
        if sel:
            self.inv_tree.focus(sel[0])
        return "break"

    def _inv_enter_pressed(self, event=None):
        """Enter in search box → pick the highlighted row immediately."""
        sel = self.inv_tree.selection()
        if sel:
            self._inv_row_to_bill()
        else:
            children = self.inv_tree.get_children()
            if children:
                self.inv_tree.selection_set(children[0])
                self._inv_row_to_bill()

    def _inv_up_to_search(self, event=None):
        """↑ at top of tree → return focus to search box."""
        sel = self.inv_tree.selection()
        if sel and not self.inv_tree.prev(sel[0]):
            self.dash_search_entry.focus()
            return "break"

    def _inv_single_click(self, event=None):
        """Single click on inventory row → select it & show in qty row."""
        sel = self.inv_tree.selection()
        if not sel:
            return
        vals = self.inv_tree.item(sel[0])["values"]
        self._qb_pending_med = vals  # store full row
        self.qb_selected_lbl.config(
            text=f"{vals[1]}  (Rs {vals[3]}, stock: {vals[4]})",
            fg=TEXT_DARK)
        # Put focus in qty box so user can immediately type quantity
        self.qb_qty.focus()
        self.qb_qty.select_range(0, tk.END)

    def _inv_row_to_bill(self, event=None):
        """Enter / double-click on inventory → select & focus qty."""
        sel = self.inv_tree.selection()
        if not sel:
            return
        vals = self.inv_tree.item(sel[0])["values"]
        self._qb_pending_med = vals
        self.qb_selected_lbl.config(
            text=f"{vals[1]}  (Rs {vals[3]}, stock: {vals[4]})",
            fg=TEXT_DARK)
        self.qb_qty.focus()
        self.qb_qty.select_range(0, tk.END)

    # ── Quick billing ──────────────────────────────────────────────

    def _qb_confirm_add(self, event=None):
        """Add the pending medicine to bill with current qty/disc."""
        if not self._qb_pending_med:
            messagebox.showinfo("Pick Medicine",
                "Search and select a medicine from the inventory list first.")
            self.dash_search_entry.focus()
            return

        vals     = self._qb_pending_med
        med_id   = vals[0]
        med_name = str(vals[1])
        stock    = int(vals[4])
        unit     = float(vals[3])

        qty_str  = self.qb_qty.get().strip()
        disc_str = self.qb_disc.get().strip() or "0"

        try:
            qty = int(qty_str)
            if qty <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Qty", "Quantity must be a positive whole number.")
            self.qb_qty.focus(); return

        try:
            disc = float(disc_str)
            if not (0 <= disc <= 100): raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Discount", "Discount must be 0–100.")
            self.qb_disc.focus(); return

        # Re-fetch fresh stock from DB (it may have changed)
        fresh = get_medicine_by_id(med_id)
        if not fresh:
            messagebox.showerror("Error", "Medicine not found in DB."); return
        if int(fresh[4]) < qty:
            messagebox.showwarning("Stock",
                f"Only {fresh[4]} unit(s) of '{med_name}' available.")
            self.qb_qty.focus(); return

        total = unit * qty * (1 - disc / 100)

        self.qb_tree.insert("", tk.END,
            values=(med_name, qty, f"{unit:.2f}", f"{disc:.0f}%", f"{total:.2f}"))
        purchase_price = float(fresh[6]) if len(fresh) > 6 else 0
        self.qb_items.append({
            "id": med_id, "name": med_name,
            "qty": qty, "unit_price": unit,
            "discount": disc, "total": total,
            "purchase_price": purchase_price,
        })
        update_stock(med_id, int(fresh[4]) - qty)

        grand = sum(i["total"] for i in self.qb_items)
        self.qb_total_lbl.config(text=f"Total:  Rs {grand:,.2f}")

        # Reset for next item
        self._qb_pending_med = None
        self.qb_selected_lbl.config(text="— pick from inventory →", fg=TEXT_LIGHT)
        self.qb_qty.delete(0, tk.END);  self.qb_qty.insert(0, "1")
        self.qb_disc.delete(0, tk.END); self.qb_disc.insert(0, "0")

        # Clear search and reload inventory, focus back to search
        self.dash_search_var.set("")
        self.dash_search_entry.focus()
        self._dash_refresh()

    def _qb_remove(self):
        sel = self.qb_tree.selection()
        if not sel:
            messagebox.showinfo("Select Row", "Click a bill row to remove it."); return
        idx  = self.qb_tree.index(sel[0])
        item = self.qb_items[idx]
        med  = get_medicine_by_id(item["id"])
        if med: update_stock(item["id"], int(med[4]) + item["qty"])
        self.qb_tree.delete(sel[0])
        self.qb_items.pop(idx)
        self.qb_total_lbl.config(
            text=f"Total:  Rs {sum(i['total'] for i in self.qb_items):,.2f}")
        self._dash_refresh()

    def _qb_clear(self):
        if self.qb_items:
            if not messagebox.askyesno("New Bill", "Clear bill and restore stock?"):
                return
        for item in self.qb_items:
            med = get_medicine_by_id(item["id"])
            if med: update_stock(item["id"], int(med[4]) + item["qty"])
        for r in self.qb_tree.get_children(): self.qb_tree.delete(r)
        self.qb_items.clear()
        self.qb_total_lbl.config(text="Total:  Rs 0.00")
        self.qb_customer.delete(0, tk.END)
        self._qb_pending_med = None
        self.qb_selected_lbl.config(text="— pick from inventory →", fg=TEXT_LIGHT)
        self._dash_refresh()

    def _qb_receipt(self):
        rows = [self.qb_tree.item(r)["values"] for r in self.qb_tree.get_children()]
        if not rows:
            messagebox.showinfo("Empty", "Add items before printing."); return

        customer = self.qb_customer.get().strip() or "Walk-in"
        grand    = sum(i["total"] for i in self.qb_items)
        bill_id  = save_bill(customer, grand, self.qb_items)
        now_str  = datetime.now().strftime("%Y-%m-%d  %I:%M %p")

        # ── Receipt text ──────────────────────────────────────────
        rc  = "=" * 44 + "\n"
        rc += "          PHARMACY RECEIPT\n"
        rc += f"  {now_str}\n"
        rc += f"  Bill #: {bill_id}     Customer: {customer}\n"
        rc += "=" * 44 + "\n"
        rc += f"  {'Medicine':<20}{'Qty':>4}{'Disc':>5}  {'Total':>10}\n"
        rc += "-" * 44 + "\n"
        for med, qty, unit, disc, total in rows:
            rc += f"  {str(med):<20}{str(qty):>4}{str(disc):>5}  {str(total):>10}\n"
        rc += "=" * 44 + "\n"
        rc += f"  {'GRAND TOTAL':>32}  Rs {grand:>8,.2f}\n"
        rc += "=" * 44 + "\n"
        rc += "      Thank you for your purchase!\n"

        # ── QR code data ──────────────────────────────────────────
        qr_data  = f"PHARMACY RECEIPT\n"
        qr_data += f"Bill#: {bill_id}\n"
        qr_data += f"Date: {now_str}\n"
        qr_data += f"Customer: {customer}\n"
        qr_data += "-" * 28 + "\n"
        for med, qty, unit, disc, total in rows:
            qr_data += f"{str(med)[:18]} x{qty} = Rs{total}\n"
        qr_data += "-" * 28 + "\n"
        qr_data += f"TOTAL: Rs {grand:,.2f}\n"
        qr_data += "Thank you!"

        # Generate QR image
        qr_img_tk = self._make_qr(qr_data)

        # ── Popup ─────────────────────────────────────────────────
        popup = tk.Toplevel(self.root)
        popup.title(f"Receipt — Bill #{bill_id}")
        popup.geometry("480x580")
        popup.config(bg=PANEL)
        popup.grab_set()
        popup.resizable(False, False)

        # Accent bar
        tk.Frame(popup, bg=TEAL, height=4).pack(fill=tk.X)

        # Receipt text — full width
        txt_frame = tk.Frame(popup, bg=CARD_BG,
                             highlightthickness=1,
                             highlightbackground=CARD_BORDER)
        txt_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=(10,4))

        txt = tk.Text(txt_frame, font=F_MONO, bg=CARD_BG, fg=TEXT_DARK,
                      relief=tk.FLAT, padx=12, pady=10,
                      width=48, height=16)
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert("1.0", rc)
        txt.config(state="disabled")

        # QR code — below receipt, small, centered
        qr_bar = tk.Frame(popup, bg=CARD_BG,
                          highlightthickness=1, highlightbackground=CARD_BORDER)
        qr_bar.pack(fill=tk.X, padx=14, pady=(0,4))

        # Regenerate smaller QR
        qr_img_small = self._make_qr(qr_data, size=100)

        if qr_img_small:
            qr_row = tk.Frame(qr_bar, bg=CARD_BG)
            qr_row.pack(pady=6)
            tk.Label(qr_row, image=qr_img_small,
                     bg=CARD_BG).pack(side=tk.LEFT, padx=(10,6))
            popup._qr_ref = qr_img_small
            info = tk.Frame(qr_row, bg=CARD_BG)
            info.pack(side=tk.LEFT, anchor="w")
            tk.Label(info, text="📱 Scan for Digital Receipt",
                     font=("Segoe UI",9,"bold"),
                     bg=CARD_BG, fg=TEXT_DARK).pack(anchor="w")
            tk.Label(info, text=f"Bill #{bill_id}  |  {customer}",
                     font=F_SMALL, bg=CARD_BG, fg=TEXT_MID).pack(anchor="w")
            tk.Label(info, text=f"Total: Rs {grand:,.2f}",
                     font=("Segoe UI",10,"bold"),
                     bg=CARD_BG, fg=SUCCESS).pack(anchor="w")
        else:
            tk.Label(qr_bar, text="Install qrcode library for QR",
                     font=F_SMALL, bg=CARD_BG, fg=TEXT_LIGHT).pack(pady=4)

        # Buttons
        bf = tk.Frame(popup, bg=PANEL)
        bf.pack(pady=(0,10))
        mbtn(bf, "🖨 Print & Close", TEAL,
             lambda: self._receipt_close(popup), width=16).pack(side=tk.LEFT, padx=5)
        mbtn(bf, "💾 Save QR", ACCENT,
             lambda: self._save_qr(qr_data, bill_id), width=11).pack(side=tk.LEFT, padx=5)
        mbtn(bf, "✖ Close", DANGER,
             lambda: self._receipt_close(popup), width=9).pack(side=tk.LEFT, padx=5)

    @staticmethod
    def _make_qr(data, size=100):
        """Generate QR code and return as Tkinter PhotoImage.
        size: pixel size of output image (default 100 for small inline)
        """
        try:
            import qrcode
            from PIL import Image, ImageTk
            import io
            qr = qrcode.QRCode(
                version=None,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=4,
                border=2,
            )
            qr.add_data(data)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            img = img.resize((size, size), Image.NEAREST)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            buf.seek(0)
            return ImageTk.PhotoImage(Image.open(buf))
        except ImportError:
            return None
        except Exception:
            return None

    def _save_qr(self, data, bill_id):
        """Save QR code as PNG image."""
        try:
            import qrcode
            path = self._ask_save(
                f"Save QR Code — Bill #{bill_id}", ".png",
                [("PNG Image", "*.png")])
            if not path: return

            qr  = qrcode.QRCode(
                version=None,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=8, border=3)
            qr.add_data(data)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            img.save(path)
            self._open_file(path)
        except ImportError:
            messagebox.showerror("Missing Library",
                "Install qrcode:\npip install qrcode[pil] pillow")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _receipt_close(self, popup):
        popup.destroy()
        for r in self.qb_tree.get_children(): self.qb_tree.delete(r)
        self.qb_items.clear()
        self.qb_total_lbl.config(text="Total:  Rs 0.00")
        self.qb_customer.delete(0, tk.END)
        self._qb_pending_med = None
        self.qb_selected_lbl.config(text="— pick from inventory →", fg=TEXT_LIGHT)
        self._dash_refresh()
    # ════════════════════════════════════════════════════════════════
    # MEDICINES PAGE
    # ════════════════════════════════════════════════════════════════
    def _build_medicines(self, p):
        p.config(bg=PANEL)
        hdr = tk.Frame(p, bg=PANEL, pady=12)
        hdr.pack(fill=tk.X, padx=24)
        tk.Label(hdr, text="Medicines", font=F_TITLE,
                 bg=PANEL, fg=TEXT_DARK).pack(side=tk.LEFT)
        tk.Frame(p, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=24)

        body = tk.Frame(p, bg=PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=24, pady=12)

        # Form card
        fc = tk.Frame(body, bg=CARD_BG,
                      highlightthickness=1, highlightbackground=CARD_BORDER)
        fc.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))

        tk.Label(fc, text="Medicine Details", font=F_HEAD,
                 bg=CARD_BG, fg=ACCENT).grid(row=0, column=0, columnspan=2,
                                              sticky="w", padx=16, pady=(14, 10))
        # ── Section: Basic Info ───────────────────────────────
        tk.Label(fc, text="── Basic Info ──", font=("Segoe UI",9,"bold"),
                 bg=CARD_BG, fg=ACCENT).grid(
                 row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14,4))

        basic_fields = [("Name", "name"), ("Stock", "stock")]
        self.med_entries = {}
        for i, (lt, key) in enumerate(basic_fields, 1):
            tk.Label(fc, text=lt, font=F_BODY, bg=CARD_BG,
                     fg=TEXT_MID).grid(row=i, column=0, sticky="w", padx=16, pady=4)
            e = mentry(fc, width=20)
            e.grid(row=i, column=1, padx=(4,16), pady=4)
            self.med_entries[key] = e

        tk.Label(fc, text="Category", font=F_BODY, bg=CARD_BG,
                 fg=TEXT_MID).grid(row=3, column=0, sticky="w", padx=16, pady=4)
        self.med_cat = ttk.Combobox(fc, width=18, font=F_BODY,
            style="Custom.TCombobox", state="readonly",
            values=["Tablet","Syrup","Injection","Capsule","Drops","Cream","Other"])
        self.med_cat.grid(row=3, column=1, padx=(4,16), pady=4)

        # ── Section: Expiry ───────────────────────────────────
        tk.Frame(fc, bg=CARD_BORDER, height=1).grid(
            row=4, column=0, columnspan=2, sticky="ew", padx=16, pady=(6,2))
        tk.Label(fc, text="── Expiry ──", font=("Segoe UI",9,"bold"),
                 bg=CARD_BG, fg=ORANGE).grid(
                 row=5, column=0, columnspan=2, sticky="w", padx=16, pady=(2,4))

        tk.Label(fc, text="Expiry Date", font=F_BODY, bg=CARD_BG,
                 fg=TEXT_MID).grid(row=6, column=0, sticky="w", padx=16, pady=4)
        e_exp = mentry(fc, width=20)
        e_exp.grid(row=6, column=1, padx=(4,16), pady=4)
        self.med_entries["expiry"] = e_exp
        tk.Label(fc, text="Format: YYYY-MM-DD", font=("Segoe UI",8),
                 bg=CARD_BG, fg=TEXT_LIGHT).grid(
                 row=7, column=0, columnspan=2, sticky="w", padx=16)

        # ── Section: Profit ───────────────────────────────────
        tk.Frame(fc, bg=CARD_BORDER, height=1).grid(
            row=8, column=0, columnspan=2, sticky="ew", padx=16, pady=(6,2))
        tk.Label(fc, text="── Profit ──", font=("Segoe UI",9,"bold"),
                 bg=CARD_BG, fg=SUCCESS).grid(
                 row=9, column=0, columnspan=2, sticky="w", padx=16, pady=(2,4))

        tk.Label(fc, text="Purchase Price", font=F_BODY, bg=CARD_BG,
                 fg=TEXT_MID).grid(row=10, column=0, sticky="w", padx=16, pady=4)
        e_purch = mentry(fc, width=20)
        e_purch.grid(row=10, column=1, padx=(4,16), pady=4)
        self.med_entries["purchase"] = e_purch
        e_purch.bind("<KeyRelease>", lambda ev: self._med_calc_profit())

        tk.Label(fc, text="Selling Price", font=F_BODY, bg=CARD_BG,
                 fg=TEXT_MID).grid(row=11, column=0, sticky="w", padx=16, pady=4)
        e_sell = mentry(fc, width=20)
        e_sell.grid(row=11, column=1, padx=(4,16), pady=4)
        self.med_entries["price"] = e_sell
        e_sell.bind("<KeyRelease>", lambda ev: self._med_calc_profit())

        # Profit display row
        tk.Label(fc, text="Profit %", font=F_BODY, bg=CARD_BG,
                 fg=TEXT_MID).grid(row=12, column=0, sticky="w", padx=16, pady=4)
        self.med_profit_lbl = tk.Label(
            fc, text="Rs 0.00  (0.0%)",
            font=("Segoe UI",10,"bold"), bg=CARD_BG, fg=SUCCESS)
        self.med_profit_lbl.grid(row=12, column=1, sticky="w", padx=(4,16), pady=4)

        # Separator before buttons
        tk.Frame(fc, bg=CARD_BORDER, height=1).grid(
            row=13, column=0, columnspan=2, sticky="ew", padx=16, pady=(6,2))

        bf = tk.Frame(fc, bg=CARD_BG)
        bf.grid(row=14, column=0, columnspan=2, padx=16, pady=(8,16), sticky="ew")
        mbtn(bf, "➕ Add",    SUCCESS, self._med_add,    width=11).grid(row=0,column=0,padx=3,pady=3)
        mbtn(bf, "✏ Update", ACCENT,  self._med_update, width=11).grid(row=0,column=1,padx=3,pady=3)
        mbtn(bf, "🗑 Delete", DANGER,  self._med_delete, width=11).grid(row=1,column=0,padx=3,pady=3)
        mbtn(bf, "✖ Clear",  GRAY,    self._med_clear,  width=11).grid(row=1,column=1,padx=3,pady=3)

        # Search + table
        right = tk.Frame(body, bg=PANEL)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        sf = tk.Frame(right, bg=PANEL)
        sf.pack(fill=tk.X, pady=(0, 8))
        self.med_sv = tk.StringVar()
        self.med_sv.trace_add("write", lambda *_: self._med_live())
        se = tk.Entry(sf, textvariable=self.med_sv, width=26, font=F_BODY,
                      bg=INPUT_BG, fg=TEXT_DARK, insertbackground=TEXT_DARK,
                      relief=tk.FLAT, bd=0, highlightthickness=1,
                      highlightbackground=INPUT_BD, highlightcolor=INPUT_FOCUS)
        se.pack(side=tk.LEFT, ipady=4)
        se.bind("<Escape>", lambda _: self.med_sv.set(""))
        mbtn(sf, "⚠ Low Stock", WARNING, self._med_filter_low,     width=11).pack(side=tk.LEFT, padx=(8, 4))
        mbtn(sf, "🗓 Expiring",  DANGER,  self._med_filter_expired, width=11).pack(side=tk.LEFT, padx=(0, 4))
        mbtn(sf, "Show All",    GRAY,    self._med_display,         width=9 ).pack(side=tk.LEFT)

        cols = ("ID", "Name", "Category", "Purchase","Selling","Profit%","Stock","Expiry")
        med_tbl_card = tk.Frame(right, bg=PANEL,
                                highlightthickness=1, highlightbackground=CARD_BORDER)
        med_tbl_card.pack(fill=tk.BOTH, expand=True)
        self.med_tree, med_outer = self._make_tree(med_tbl_card, cols, height=22)
        med_outer.pack(fill=tk.BOTH, expand=True)
        self.med_tree.column("ID",       width=42, stretch=False)
        self.med_tree.column("Name",     width=170)
        self.med_tree.column("Category", width=90)
        self.med_tree.column("Purchase", width=80)
        self.med_tree.column("Selling",  width=80)
        self.med_tree.column("Profit%",  width=65)
        self.med_tree.column("Stock",    width=55)
        self.med_tree.column("Expiry",   width=100)
        self.med_tree.bind("<<TreeviewSelect>>", self._med_select)
        # Alternating row colors
        self.med_tree.tag_configure("odd",     background="#f8fafc")
        self.med_tree.tag_configure("even",    background="#ffffff")
        self.med_tree.tag_configure("low",     background="#fff1f2", foreground=DANGER)
        self.med_tree.tag_configure("expired", background="#fff7ed", foreground=ORANGE)
        self.med_tree.tag_configure("outof",   background="#f1f5f9", foreground="#94a3b8")

    def _med_display(self, rows=None):
        for r in self.med_tree.get_children():
            self.med_tree.delete(r)
        today = date.today().isoformat()
        all_rows = rows if rows is not None else get_medicines()
        for idx, row in enumerate(all_rows):
            sell   = float(row[3])
            purch  = float(row[6]) if len(row) > 6 else 0
            profit = sell - purch
            pct    = round((profit / sell * 100), 1) if sell > 0 else 0
            display = (row[0], row[1], row[2],
                       f"{purch:.2f}", f"{sell:.2f}",
                       f"{pct:.1f}%",
                       row[4], row[5])
            if str(row[5]) < today:
                tag = ("expired",)
            elif int(row[4]) == 0:
                tag = ("outof",)
            elif int(row[4]) <= LOW_STOCK_THRESHOLD:
                tag = ("low",)
            else:
                tag = ("even",) if idx % 2 == 0 else ("odd",)
            self.med_tree.insert("", tk.END, values=display, tags=tag)

    def _med_live(self):
        q = self.med_sv.get().strip()
        self._med_display(search_medicine(q) if q else None)

    def _med_live(self):
        q = self.med_sv.get().strip()
        self._med_display(search_medicine(q) if q else None)

    def _med_calc_profit(self):
        """Auto-calculate and show profit when price/purchase changes."""
        try:
            sell  = float(self.med_entries["price"].get() or 0)
            purch = float(self.med_entries["purchase"].get() or 0)
            prof  = sell - purch
            pct   = round((prof / sell * 100), 1) if sell > 0 else 0
            color = SUCCESS if prof >= 0 else DANGER
            self.med_profit_lbl.config(
                text=f"Rs {prof:.2f}  ({pct:.1f}%)",
                fg=color)
        except Exception:
            self.med_profit_lbl.config(text="Rs 0  (0%)", fg=TEXT_MID)

    def _med_filter_low(self):
        """Show only low-stock medicines (stock <= threshold)."""
        self.med_sv.set("")
        self._med_display(get_low_stock(LOW_STOCK_THRESHOLD))

    def _med_filter_expired(self):
        """Show only expired medicines."""
        self.med_sv.set("")
        self._med_display(get_expired())

    def _med_select(self, _=None):
        sel = self.med_tree.selection()
        if not sel: return
        vals = self.med_tree.item(sel[0])["values"]
        self.selected_id = vals[0]
        for e in self.med_entries.values(): e.delete(0, tk.END)
        self.med_cat.set("")
        self.med_entries["name"].insert(0,     str(vals[1]))
        self.med_entries["stock"].insert(0,    str(vals[4]))
        self.med_cat.set(str(vals[2]))
        self.med_entries["expiry"].insert(0,   str(vals[5]))
        self.med_entries["purchase"].insert(0, str(vals[6]) if len(vals) > 6 else "0")
        self.med_entries["price"].insert(0,    str(vals[3]))
        self._med_calc_profit()
        self._med_calc_profit()

    def _med_clear(self, keep_id=False):
        if not keep_id: self.selected_id = None
        for e in self.med_entries.values(): e.delete(0, tk.END)
        self.med_cat.set("")
        self.med_profit_lbl.config(text="Rs 0.00  (0.0%)", fg=SUCCESS)

    def _get_form(self):
        return (self.med_entries["name"].get().strip(),
                self.med_cat.get().strip(),
                self.med_entries["price"].get().strip(),
                self.med_entries["stock"].get().strip(),
                self.med_entries["expiry"].get().strip())

    def _validate_form(self, v):
        name, cat, price, stock, expiry = v
        if not all([name, cat, price, stock, expiry]):
            messagebox.showwarning("Incomplete", "All fields are required."); return False
        try: float(price)
        except ValueError:
            messagebox.showerror("Invalid", "Price must be a number."); return False
        try: int(stock)
        except ValueError:
            messagebox.showerror("Invalid", "Stock must be a whole number."); return False
        return True

    def _med_add(self):
        v = self._get_form()
        if not self._validate_form(v): return
        add_medicine(*v)
        self._med_clear(); self._med_display()
        messagebox.showinfo("Added", f"'{v[0]}' added.")

    def _med_update(self):
        if not self.selected_id:
            messagebox.showinfo("Select", "Click a row first."); return
        v = self._get_form()
        if not self._validate_form(v): return
        update_medicine(self.selected_id, *v)
        self._med_clear(); self._med_display()
        messagebox.showinfo("Updated", f"'{v[0]}' updated.")

    def _med_delete(self):
        if not self.selected_id:
            messagebox.showinfo("Select", "Click a row first."); return
        if not messagebox.askyesno("Confirm", "Delete this medicine?"): return
        delete_medicine(self.selected_id)
        self._med_clear(); self._med_display()

    # ════════════════════════════════════════════════════════════════
    # BILL HISTORY PAGE
    # ════════════════════════════════════════════════════════════════
    def _build_bill_history(self, p):
        p.config(bg=PANEL)
        hdr = tk.Frame(p, bg=PANEL, pady=12)
        hdr.pack(fill=tk.X, padx=24)
        tk.Label(hdr, text="Bill History", font=F_TITLE,
                 bg=PANEL, fg=TEXT_DARK).pack(side=tk.LEFT)
        # Export buttons
        mbtn(hdr, "📄 PDF",   DANGER,  self._bh_export_pdf,  width=9).pack(side=tk.RIGHT, padx=3)
        mbtn(hdr, "📊 Excel", SUCCESS, self._bh_export_excel, width=9).pack(side=tk.RIGHT, padx=3)
        mbtn(hdr, "📋 CSV",   ACCENT,  self._bh_export_csv,  width=9).pack(side=tk.RIGHT, padx=3)

        # Filter bar
        fb = tk.Frame(p, bg=PANEL)
        fb.pack(fill=tk.X, padx=24, pady=4)

        tk.Label(fb, text="Date (YYYY-MM-DD):", font=F_BODY,
                 bg=PANEL, fg=TEXT_MID).pack(side=tk.LEFT)
        self.bh_date_var = tk.StringVar(value=date.today().isoformat())
        de = mentry(fb, width=14)
        de.config(textvariable=self.bh_date_var)
        de.pack(side=tk.LEFT, padx=6, ipady=4)
        mbtn(fb, "Filter",   ACCENT, self._bh_load, width=8).pack(side=tk.LEFT, padx=4)
        mbtn(fb, "All Bills", GRAY,  lambda: (self.bh_date_var.set(""), self._bh_load()), width=9).pack(side=tk.LEFT, padx=4)

        tk.Frame(p, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=24, pady=4)

        body = tk.Frame(p, bg=PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=24, pady=(4, 12))
        body.columnconfigure(0, weight=2)
        body.columnconfigure(1, weight=3)
        body.rowconfigure(0, weight=1)

        # Bills list
        left = tk.Frame(body, bg=PANEL)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        tk.Label(left, text="Bills", font=F_HEAD,
                 bg=PANEL, fg=TEXT_MID).grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.bh_bill_tree, bh_outer = self._make_tree(
            left, ("Bill#", "Date", "Time", "Customer", "Total (Rs)"), height=28)
        bh_outer.grid(row=1, column=0, sticky="nsew")
        self.bh_bill_tree.column("Bill#",      width=55, stretch=False)
        self.bh_bill_tree.column("Date",       width=100)
        self.bh_bill_tree.column("Time",       width=80)
        self.bh_bill_tree.column("Customer",   width=120)
        self.bh_bill_tree.column("Total (Rs)", width=100)
        self.bh_bill_tree.bind("<<TreeviewSelect>>", self._bh_select)

        # Bill items detail
        right2 = tk.Frame(body, bg=PANEL)
        right2.grid(row=0, column=1, sticky="nsew")
        right2.rowconfigure(1, weight=1)
        right2.columnconfigure(0, weight=1)

        self.bh_detail_lbl = tk.Label(right2, text="Select a bill to see items",
                                       font=F_HEAD, bg=PANEL, fg=TEXT_MID)
        self.bh_detail_lbl.grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.bh_item_tree, bi_outer = self._make_tree(
            right2, ("Medicine", "Qty", "Unit Price", "Disc%", "Total"), height=28)
        bi_outer.grid(row=1, column=0, sticky="nsew")
        self.bh_item_tree.column("Medicine",   width=200)
        self.bh_item_tree.column("Qty",        width=60)
        self.bh_item_tree.column("Unit Price", width=110)
        self.bh_item_tree.column("Disc%",      width=60)
        self.bh_item_tree.column("Total",      width=100)

    def _bh_load(self):
        for r in self.bh_bill_tree.get_children():
            self.bh_bill_tree.delete(r)
        for r in self.bh_item_tree.get_children():
            self.bh_item_tree.delete(r)
        d = self.bh_date_var.get().strip()
        bills = get_bills(d if d else None)
        for bill in bills:
            # bill = (id, date, time, customer, grand_total)
            self.bh_bill_tree.insert("", tk.END,
                values=(bill[0], bill[1], bill[2], bill[3], f"{bill[4]:,.2f}"))

    def _bh_select(self, _=None):
        sel = self.bh_bill_tree.selection()
        if not sel: return
        vals = self.bh_bill_tree.item(sel[0])["values"]
        bill_id  = vals[0]
        customer = vals[3]
        total    = vals[4]
        self.bh_detail_lbl.config(
            text=f"Bill #{bill_id} — {customer}   |   Total: Rs {total}")
        for r in self.bh_item_tree.get_children():
            self.bh_item_tree.delete(r)
        for item in get_bill_items(bill_id):
            # item = (medicine, qty, unit_price, discount, total)
            self.bh_item_tree.insert("", tk.END,
                values=(item[0], item[1], f"{item[2]:.2f}",
                        f"{item[3]:.0f}%", f"{item[4]:.2f}"))

    # ════════════════════════════════════════════════════════════════
    # REPORTS PAGE
    # ════════════════════════════════════════════════════════════════
    def _build_reports(self, p):
        p.config(bg=PANEL)

        # ── Header ────────────────────────────────────────────────
        hdr = tk.Frame(p, bg=PANEL, pady=12)
        hdr.pack(fill=tk.X, padx=24)
        tk.Label(hdr, text="Reports", font=F_TITLE,
                 bg=PANEL, fg=TEXT_DARK).pack(side=tk.LEFT)
        mbtn(hdr, "↺ Refresh",  ACCENT,  self._rep_refresh,     width=10).pack(side=tk.RIGHT, padx=3, pady=4)
        mbtn(hdr, "📄 PDF",     DANGER,  self._rep_export_pdf,   width=9).pack(side=tk.RIGHT, padx=3, pady=4)
        mbtn(hdr, "📊 Excel",   SUCCESS, self._rep_export_excel, width=9).pack(side=tk.RIGHT, padx=3, pady=4)
        mbtn(hdr, "📋 CSV",     ACCENT,  self._rep_export_csv,   width=9).pack(side=tk.RIGHT, padx=3, pady=4)
        tk.Frame(p, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=24)

        # ── Inventory Value Cards ─────────────────────────────────
        tk.Label(p, text="📦  Inventory Value Summary",
                 font=F_HEAD, bg=PANEL, fg=TEXT_MID).pack(
                 anchor="w", padx=24, pady=(10, 4))

        cr = tk.Frame(p, bg=PANEL)
        cr.pack(fill=tk.X, padx=24, pady=(0, 8))
        self.inv_val_cards = {}

        for i, (key, lbl_t, color, tip) in enumerate([
            ("total_items", "💊 Total Items",       ACCENT,  "Total medicines in stock"),
            ("cost_value",  "💵 Total Cost (Rs)",   WARNING, "Total purchase cost of all inventory"),
        ]):
            card = tk.Frame(cr, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
            card.grid(row=0, column=i, sticky="nsew", padx=4, ipady=4)
            cr.columnconfigure(i, weight=1)
            tk.Frame(card, bg=color, height=3).pack(fill=tk.X)
            tk.Label(card, text=lbl_t,  font=F_SMALL,
                     bg=CARD_BG, fg=TEXT_MID).pack(anchor="w", padx=10, pady=(6,0))
            v = tk.Label(card, text="—", font=F_STAT, bg=CARD_BG, fg=color)
            v.pack(anchor="w", padx=10, pady=(2,4))
            tk.Label(card, text=tip, font=("Segoe UI",8),
                     bg=CARD_BG, fg=TEXT_LIGHT).pack(anchor="w", padx=10, pady=(0,6))
            self.inv_val_cards[key] = v

        # ── Full Inventory Table ──────────────────────────────────
        self.rep_count_lbl = tk.Label(
            p, text="📋  Full Inventory — Purchase | Selling | Profit  (0 items)",
            font=F_HEAD, bg=PANEL, fg=TEXT_MID)
        self.rep_count_lbl.pack(anchor="w", padx=24, pady=(0, 4))

        cols = ("ID","Name","Category",
                "Purchase","Selling","Profit","Margin%",
                "Stock","Value (Rs)","Expiry")

        rep_wrap = tk.Frame(p, bg=PANEL,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
        rep_wrap.pack(fill=tk.BOTH, expand=True, padx=24)

        self.rep_tree, rep_outer = self._make_tree(rep_wrap, cols, height=16)
        rep_outer.pack(fill=tk.BOTH, expand=True)

        self.rep_tree.column("ID",        width=40,  stretch=False)
        self.rep_tree.column("Name",      width=170)
        self.rep_tree.column("Category",  width=90)
        self.rep_tree.column("Purchase",  width=80)
        self.rep_tree.column("Selling",   width=80)
        self.rep_tree.column("Profit",    width=75)
        self.rep_tree.column("Margin%",   width=65)
        self.rep_tree.column("Stock",     width=55)
        self.rep_tree.column("Value (Rs)",width=90)
        self.rep_tree.column("Expiry",    width=95)

        self.rep_tree.tag_configure("odd",     background="#f8fafc")
        self.rep_tree.tag_configure("even",    background="#ffffff")
        self.rep_tree.tag_configure("low",     background="#fff1f2", foreground=DANGER)
        self.rep_tree.tag_configure("expired", background="#fff7ed", foreground=ORANGE)
        self.rep_tree.tag_configure("outof",   background="#f1f5f9", foreground="#94a3b8")
        self.rep_tree.tag_configure("profit",  background="#f0fdf4", foreground=SUCCESS)

        # Total Cost Inventory — prominent display
        cost_bar = tk.Frame(p, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
        cost_bar.pack(fill=tk.X, padx=24, pady=(4,0))

        tk.Label(cost_bar, text="📦  Total Cost Inventory:",
                 font=F_HEAD, bg=CARD_BG, fg=WARNING).pack(side=tk.LEFT, padx=14, pady=8)
        self.rep_cost_total_lbl = tk.Label(
            cost_bar, text="Rs 0",
            font=("Segoe UI",14,"bold"), bg=CARD_BG, fg=WARNING)
        self.rep_cost_total_lbl.pack(side=tk.LEFT, padx=4)
        tk.Label(cost_bar, text="(total purchase cost of all stock in hand)",
                 font=F_SMALL, bg=CARD_BG, fg=TEXT_LIGHT).pack(side=tk.LEFT, padx=8)

        self.rep_sum = tk.Label(p, text="", font=F_SMALL,
                                bg=PANEL, fg=TEXT_MID)
        self.rep_sum.pack(anchor="w", padx=24, pady=(4,8))

    def _rep_refresh(self):
        # Update table
        for r in self.rep_tree.get_children():
            self.rep_tree.delete(r)
        today = date.today().isoformat()
        total_sell = total_cost = total_profit = 0

        all_meds = get_medicines()
        for idx, row in enumerate(all_meds):
            sell   = float(row[3])
            # purchase_price is col 6 if exists, else 0
            purch  = float(row[6]) if (len(row) > 6 and row[6] is not None) else 0.0
            stock  = int(row[4])
            prof   = round(sell - purch, 2)
            pct    = round((prof / sell * 100), 1) if sell > 0 else 0
            s_val  = round(sell * stock, 2)
            total_sell   += s_val
            total_cost   += purch * stock
            total_profit += prof * stock

            if str(row[5]) < today:
                tag = ("expired",)
            elif stock == 0:
                tag = ("outof",)
            elif stock <= LOW_STOCK_THRESHOLD:
                tag = ("low",)
            elif prof > 0:
                tag = ("profit",)
            else:
                tag = ("even",) if idx % 2 == 0 else ("odd",)

            self.rep_tree.insert("", tk.END, values=(
                row[0], row[1], row[2],
                f"{purch:.2f}", f"{sell:.2f}",
                f"{prof:.2f}", f"{pct:.1f}%",
                stock, f"{s_val:.2f}", row[5]
            ), tags=tag)

        # Use computed total_cost from table (most accurate)
        # Fall back to DB value if table had no purchase prices
        db_inv = get_inventory_value()
        final_cost = total_cost if total_cost > 0 else db_inv["cost_value"]
        self.inv_val_cards["total_items"].config(text=f"{db_inv['total_items']:,}")
        self.inv_val_cards["cost_value"].config( text=f"Rs {final_cost:,.0f}")
        self.rep_cost_total_lbl.config(
            text=f"Rs {final_cost:,.2f}",
            fg=WARNING if final_cost > 0 else TEXT_LIGHT)
        self.rep_count_lbl.config(
            text=f"📋  Full Inventory — Purchase | Selling | Profit  "
                 f"({db_inv['total_items']:,} items)")
        self.rep_sum.config(
            text=f"Total Medicines: {db_inv['total_items']:,}   |   "
                 f"Generated: {datetime.now().strftime('%Y-%m-%d %I:%M %p')}")

    # ════════════════════════════════════════════════════════════════
    # SUPPLIERS PAGE
    # ════════════════════════════════════════════════════════════════
    def _build_suppliers(self, p):
        p.config(bg=PANEL)
        hdr = tk.Frame(p, bg=PANEL, pady=12)
        hdr.pack(fill=tk.X, padx=24)
        tk.Label(hdr, text="Suppliers", font=F_TITLE,
                 bg=PANEL, fg=TEXT_DARK).pack(side=tk.LEFT)
        mbtn(hdr, "📄 PDF",   DANGER,  self._sup_export_pdf,  width=9).pack(side=tk.RIGHT, padx=3)
        mbtn(hdr, "📊 Excel", SUCCESS, self._sup_export_excel, width=9).pack(side=tk.RIGHT, padx=3)
        mbtn(hdr, "📋 CSV",   ACCENT,  self._sup_export_csv,  width=9).pack(side=tk.RIGHT, padx=3)
        tk.Frame(p, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=24)

        body = tk.Frame(p, bg=PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=24, pady=12)

        fc = tk.Frame(body, bg=CARD_BG,
                      highlightthickness=1, highlightbackground=CARD_BORDER)
        fc.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))

        tk.Label(fc, text="Supplier Details", font=F_HEAD,
                 bg=CARD_BG, fg=PURPLE).grid(row=0,column=0,columnspan=2,
                                              sticky="w",padx=16,pady=(14,10))
        sup_fields = [("Contact Name","sup_name"),("Company","sup_company"),
                      ("Phone","sup_phone"),("Email","sup_email"),
                      ("Address","sup_address"),("Notes","sup_notes")]
        self.sup_entries = {}
        for i, (lt, key) in enumerate(sup_fields, 1):
            tk.Label(fc, text=lt, font=F_BODY, bg=CARD_BG,
                     fg=TEXT_MID).grid(row=i,column=0,sticky="w",padx=16,pady=4)
            e = mentry(fc, width=18)
            e.grid(row=i,column=1,padx=(4,16),pady=4)
            self.sup_entries[key] = e

        bf = tk.Frame(fc, bg=CARD_BG)
        bf.grid(row=8,column=0,columnspan=2,padx=16,pady=(14,14),sticky="ew")
        mbtn(bf,"➕ Add",    SUCCESS, self._sup_add,    width=10).grid(row=0,column=0,padx=3,pady=3)
        mbtn(bf,"✏ Update", PURPLE,  self._sup_update, width=10).grid(row=0,column=1,padx=3,pady=3)
        mbtn(bf,"🗑 Delete", DANGER,  self._sup_delete, width=10).grid(row=1,column=0,padx=3,pady=3)
        mbtn(bf,"✖ Clear",  GRAY,    self._sup_clear,  width=10).grid(row=1,column=1,padx=3,pady=3)

        tk.Frame(fc, bg=CARD_BORDER, height=1).grid(
            row=9, column=0, columnspan=2, sticky="ew", padx=16, pady=6)
        tk.Label(fc, text="💳 Record Payment", font=F_HEAD,
                 bg=CARD_BG, fg=TEAL).grid(row=10,column=0,columnspan=2,
                                            sticky="w",padx=16,pady=(4,8))
        self.pay_entries = {}
        for i, (lt, key) in enumerate([("Amount (Rs)","pay_amount"),
                                        ("Date (YYYY-MM-DD)","pay_date")], 11):
            tk.Label(fc, text=lt, font=F_BODY, bg=CARD_BG,
                     fg=TEXT_MID).grid(row=i,column=0,sticky="w",padx=16,pady=4)
            e = mentry(fc, width=18)
            e.grid(row=i,column=1,padx=(4,16),pady=4)
            self.pay_entries[key] = e

        tk.Label(fc,text="Method",font=F_BODY,bg=CARD_BG,fg=TEXT_MID).grid(
            row=13,column=0,sticky="w",padx=16,pady=4)
        self.pay_method = ttk.Combobox(fc, width=16, font=F_BODY,
            style="Custom.TCombobox", state="readonly",
            values=["Cash","Bank Transfer","Cheque","Online"])
        self.pay_method.set("Cash")
        self.pay_method.grid(row=13,column=1,padx=(4,16),pady=4)

        tk.Label(fc,text="Description",font=F_BODY,bg=CARD_BG,fg=TEXT_MID).grid(
            row=14,column=0,sticky="w",padx=16,pady=4)
        self.pay_desc = mentry(fc, width=18)
        self.pay_desc.grid(row=14,column=1,padx=(4,16),pady=4)

        mbtn(fc,"💳 Record Payment", TEAL, self._pay_add, width=22).grid(
            row=15,column=0,columnspan=2,padx=16,pady=(10,16),sticky="ew")

        # Right: supplier + payment tables
        right = tk.Frame(body, bg=PANEL)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        right.rowconfigure(1, weight=2)
        right.rowconfigure(3, weight=1)
        right.columnconfigure(0, weight=1)

        tk.Label(right, text="Suppliers List", font=F_HEAD, bg=PANEL, fg=TEXT_MID).grid(
            row=0, column=0, sticky="w", pady=(0, 4))

        self.sup_tree, so = self._make_tree(right,
            ("ID","Name","Company","Phone","Email","Address"), height=10)
        so.grid(row=1,column=0,sticky="nsew",pady=(0,8))
        self.sup_tree.column("ID",      width=45,stretch=False)
        self.sup_tree.column("Name",    width=140)
        self.sup_tree.column("Company", width=150)
        self.sup_tree.column("Phone",   width=120)
        self.sup_tree.column("Email",   width=160)
        self.sup_tree.column("Address", width=160)
        self.sup_tree.bind("<<TreeviewSelect>>", self._sup_select)

        tk.Label(right, text="Payment History (selected supplier)",
                 font=F_HEAD, bg=PANEL, fg=TEXT_MID).grid(row=2, column=0, sticky="w", pady=(0, 4))

        self.pay_tree, po = self._make_tree(right,
            ("ID","Amount (Rs)","Date","Method","Description"), height=7)
        po.grid(row=3,column=0,sticky="nsew")
        self.pay_tree.column("ID",          width=45,stretch=False)
        self.pay_tree.column("Amount (Rs)", width=120)
        self.pay_tree.column("Date",        width=110)
        self.pay_tree.column("Method",      width=120)
        self.pay_tree.column("Description", width=200)

        bot = tk.Frame(right, bg=PANEL)
        bot.grid(row=4,column=0,sticky="ew",pady=(6,0))
        mbtn(bot,"🗑 Delete Payment",DANGER,self._pay_delete,width=16).pack(side=tk.LEFT)
        self.sup_total_lbl = tk.Label(bot,text="",font=F_BODY,bg=PANEL,fg=TEAL)
        self.sup_total_lbl.pack(side=tk.RIGHT)

    def _sup_display(self):
        for r in self.sup_tree.get_children(): self.sup_tree.delete(r)
        for row in get_suppliers():
            self.sup_tree.insert("", tk.END, values=row[:6])

    def _sup_select(self, _=None):
        sel = self.sup_tree.selection()
        if not sel: return
        self.sup_selected_id = self.sup_tree.item(sel[0])["values"][0]
        full = get_supplier_by_id(self.sup_selected_id)
        if not full: return
        self._sup_clear(keep_id=True)
        for k, v in zip(["sup_name","sup_company","sup_phone",
                          "sup_email","sup_address","sup_notes"], full[1:]):
            self.sup_entries[k].insert(0, str(v))
        self._pay_display()

    def _sup_clear(self, keep_id=False):
        if not keep_id: self.sup_selected_id = None
        for e in self.sup_entries.values(): e.delete(0, tk.END)

    def _sup_add(self):
        n=self.sup_entries["sup_name"].get().strip()
        c=self.sup_entries["sup_company"].get().strip()
        ph=self.sup_entries["sup_phone"].get().strip()
        if not all([n,c,ph]):
            messagebox.showwarning("Required","Name, Company, Phone required."); return
        add_supplier(n,c,ph,
                     self.sup_entries["sup_email"].get().strip(),
                     self.sup_entries["sup_address"].get().strip(),
                     self.sup_entries["sup_notes"].get().strip())
        self._sup_clear(); self._sup_display()

    def _sup_update(self):
        if not self.sup_selected_id:
            messagebox.showinfo("Select","Select a supplier first."); return
        n=self.sup_entries["sup_name"].get().strip()
        c=self.sup_entries["sup_company"].get().strip()
        ph=self.sup_entries["sup_phone"].get().strip()
        if not all([n,c,ph]):
            messagebox.showwarning("Required","Name, Company, Phone required."); return
        update_supplier(self.sup_selected_id,n,c,ph,
                        self.sup_entries["sup_email"].get().strip(),
                        self.sup_entries["sup_address"].get().strip(),
                        self.sup_entries["sup_notes"].get().strip())
        self._sup_clear(); self._sup_display()

    def _sup_delete(self):
        if not self.sup_selected_id:
            messagebox.showinfo("Select","Select a supplier first."); return
        s=get_supplier_by_id(self.sup_selected_id)
        if not messagebox.askyesno("Confirm",
                f"Delete '{s[1]}' and all payments?"): return
        delete_supplier(self.sup_selected_id)
        self.sup_selected_id=None
        self._sup_clear(); self._sup_display()
        for r in self.pay_tree.get_children(): self.pay_tree.delete(r)
        self.sup_total_lbl.config(text="")

    def _pay_display(self):
        for r in self.pay_tree.get_children(): self.pay_tree.delete(r)
        if not self.sup_selected_id: return
        for row in get_payments(self.sup_selected_id):
            self.pay_tree.insert("", tk.END, values=row)
        total=get_supplier_total_paid(self.sup_selected_id)
        self.sup_total_lbl.config(text=f"Total Paid: Rs {total:,.2f}")

    def _pay_add(self):
        if not self.sup_selected_id:
            messagebox.showinfo("Select","Select a supplier first."); return
        amt=self.pay_entries["pay_amount"].get().strip()
        dt=self.pay_entries["pay_date"].get().strip()
        if not amt or not dt:
            messagebox.showwarning("Required","Amount and Date required."); return
        try:
            a=float(amt)
            if a<=0: raise ValueError
        except ValueError:
            messagebox.showerror("Invalid","Amount must be positive."); return
        add_payment(self.sup_selected_id,a,dt,
                    self.pay_method.get(),self.pay_desc.get().strip())
        self.pay_entries["pay_amount"].delete(0,tk.END)
        self.pay_entries["pay_date"].delete(0,tk.END)
        self.pay_desc.delete(0,tk.END)
        self._pay_display()

    def _pay_delete(self):
        sel=self.pay_tree.selection()
        if not sel:
            messagebox.showinfo("Select","Select a payment row."); return
        pid=self.pay_tree.item(sel[0])["values"][0]
        if not messagebox.askyesno("Confirm","Delete this payment?"): return
        delete_payment(pid); self._pay_display()

    # ════════════════════════════════════════════════════════════════
    # AUTO BACKUP + REMINDER + ARCHIVE
    # ════════════════════════════════════════════════════════════════

    def _startup_tasks(self):
        """Run after app loads: auto backup + weekly reminder check."""
        threading.Thread(target=self._auto_backup, daemon=True).start()
        record_daily_snapshot()
        self._check_backup_reminder()
        self._check_archive_reminder()
        self._check_weekly_popup()
        self._check_monthly_popup()

    # ── Auto Backup ───────────────────────────────────────────────

    def _auto_backup(self):
        """
        Silently copies pharmacy.db to a backup folder every day.
        Keeps last 30 daily backups — older ones deleted automatically.
        Backup location: same folder as app → PharmacyBackups        """
        try:
            import sqlite3 as _sq
            src = os.path.abspath("pharmacy.db")
            if not os.path.exists(src):
                return

            # Backup folder next to pharmacy.db
            backup_dir = os.path.join(os.path.dirname(src), "PharmacyBackups")
            os.makedirs(backup_dir, exist_ok=True)

            today     = date.today().isoformat()
            dest_name = f"pharmacy_backup_{today}.db"
            dest      = os.path.join(backup_dir, dest_name)

            # Only backup once per day
            if not os.path.exists(dest):
                shutil.copy2(src, dest)

            # Delete backups older than 30 days
            cutoff = date.today().toordinal() - 30
            for f in os.listdir(backup_dir):
                if f.startswith("pharmacy_backup_") and f.endswith(".db"):
                    try:
                        d_str = f.replace("pharmacy_backup_","").replace(".db","")
                        d_ord = date.fromisoformat(d_str).toordinal()
                        if d_ord < cutoff:
                            os.remove(os.path.join(backup_dir, f))
                    except Exception:
                        pass

        except Exception as e:
            pass   # Never crash app due to backup failure

    # ── Backup Reminder ───────────────────────────────────────────

    def _check_backup_reminder(self):
        """
        Shows reminder popup once a week to copy backup folder to USB/Drive.
        Stores last reminder date in a small settings file.
        """
        settings_file = "pharmacy_settings.txt"
        today         = date.today()
        last_reminder = None

        try:
            if os.path.exists(settings_file):
                with open(settings_file, "r") as f:
                    for line in f:
                        if line.startswith("last_backup_reminder="):
                            val = line.strip().split("=")[1]
                            last_reminder = date.fromisoformat(val)
        except Exception:
            pass

        # Show reminder if never shown OR more than 7 days ago
        days_since = (today - last_reminder).days if last_reminder else 999
        if days_since >= 7:
            self.root.after(500, self._show_backup_reminder)
            # Save today as last reminder date
            try:
                lines = []
                if os.path.exists(settings_file):
                    with open(settings_file, "r") as f:
                        lines = [l for l in f.readlines()
                                 if not l.startswith("last_backup_reminder=")]
                lines.append("last_backup_reminder=" + today.isoformat() + "\n")
                with open(settings_file, "w") as f:
                    f.writelines(lines)
            except Exception:
                pass

    def _show_backup_reminder(self):
        """Show weekly backup reminder popup."""
        backup_dir = os.path.join(os.path.dirname(
            os.path.abspath("pharmacy.db")), "PharmacyBackups")

        popup = tk.Toplevel(self.root)
        popup.title("Weekly Backup Reminder")
        popup.geometry("420x260")
        popup.config(bg=PANEL)
        popup.grab_set()
        popup.resizable(False, False)

        # Header
        hdr = tk.Frame(popup, bg=WARNING, height=6)
        hdr.pack(fill=tk.X)

        tk.Label(popup, text="🛡️  Weekly Backup Reminder",
                 font=("Segoe UI", 13, "bold"),
                 bg=PANEL, fg=TEXT_DARK).pack(pady=(18, 4))

        tk.Label(popup,
                 text="Your data has been automatically backed up today.\n"
                      "Please also copy your backup folder to\n"
                      "USB Drive or Google Drive for extra safety.",
                 font=F_BODY, bg=PANEL, fg=TEXT_MID,
                 justify="center").pack(pady=(4, 8))

        tk.Label(popup, text=f"📁  Backup folder:",
                 font=F_SMALL, bg=PANEL, fg=TEXT_MID).pack()
        tk.Label(popup, text=backup_dir,
                 font=("Segoe UI", 8), bg=PANEL, fg=ACCENT,
                 wraplength=380).pack(pady=(2, 12))

        bf = tk.Frame(popup, bg=PANEL)
        bf.pack()
        mbtn(bf, "📂 Open Backup Folder", ACCENT,
             lambda: (os.startfile(backup_dir) if os.path.exists(backup_dir)
                      else None),
             width=22).pack(side=tk.LEFT, padx=6)
        mbtn(bf, "✓ Got It", SUCCESS, popup.destroy, width=10).pack(side=tk.LEFT, padx=6)

    # ── Archive Old Bills ─────────────────────────────────────────

    def _check_archive_reminder(self):
        """
        If bills older than 1 year exist → offer to archive them.
        Archive = export to Excel then delete from DB.
        """
        try:
            conn = __import__('sqlite3').connect("pharmacy.db")
            cutoff = (date.today().replace(year=date.today().year - 1)).isoformat()
            count  = conn.execute(
                "SELECT COUNT(*) FROM bills WHERE bill_date < ?",
                (cutoff,)).fetchone()[0]
            conn.close()
            if count > 0:
                self.root.after(1500,
                    lambda: self._offer_archive(count, cutoff))
        except Exception:
            pass

    def _offer_archive(self, count, cutoff):
        """Ask user if they want to archive old bills."""
        msg = (
            f"There are {count:,} bills older than 1 year.\n\n"
            "Archiving will:\n"
            "  - Export them to Excel\n"
            "  - Remove from database\n"
            "  - Keep software fast\n\n"
            "Archive old bills now?"
        )
        answer = messagebox.askyesno("Archive Old Bills", msg, icon="question")
        if answer:
            self._do_archive(cutoff)

    def _do_archive(self, cutoff):
        """Export old bills to Excel then delete from DB."""
        path = filedialog.asksaveasfilename(
            title="Save Archive as Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx"), ("All Files", "*.*")],
            initialfile=f"bills_archive_{date.today().isoformat()}.xlsx",
        )
        if not path:
            return

        try:
            import sqlite3 as _sq
            conn = _sq.connect("pharmacy.db")

            # Fetch old bills with items
            bills = conn.execute(
                "SELECT id,bill_date,bill_time,customer_name,grand_total "
                "FROM bills WHERE bill_date < ? ORDER BY bill_date",
                (cutoff,)).fetchall()

            rows = []
            for b in bills:
                items = conn.execute(
                    "SELECT medicine,qty,unit_price,discount,total "
                    "FROM bill_items WHERE bill_id=?", (b[0],)).fetchall()
                if items:
                    for it in items:
                        rows.append((b[0], b[1], b[2], b[3], b[4],
                                     it[0], it[1], it[2], it[3], it[4]))
                else:
                    rows.append((b[0], b[1], b[2], b[3], b[4],
                                 "", "", "", "", ""))

            hdrs = ["Bill#","Date","Time","Customer","Grand Total",
                    "Medicine","Qty","Unit Price","Disc%","Item Total"]
            self._export_excel(path, "Archive", hdrs, rows)

            # Delete old bills + items from DB
            bill_ids = [str(b[0]) for b in bills]
            if bill_ids:
                ids_str = ",".join(bill_ids)
                conn.execute(f"DELETE FROM bill_items WHERE bill_id IN ({ids_str})")
                conn.execute(f"DELETE FROM bills WHERE id IN ({ids_str})")
                conn.commit()
            conn.close()

            messagebox.showinfo(
                "Archive Complete",
                f"Done! {len(bills):,} old bills archived.\nRemoved from database.\n\nSaved: {path}")
            try:
                os.startfile(path)
            except Exception:
                pass

        except Exception as e:
            messagebox.showerror("Archive Error", "Error during archive:\n" + str(e))

    # ════════════════════════════════════════════════════════════════
    # SUMMARY PAGES — Daily / Weekly / Monthly
    # ════════════════════════════════════════════════════════════════

    def _build_summary_page(self, p, period):
        """Generic summary page builder used by all 3 periods."""
        p.config(bg=PANEL)

        icons = {"Daily": "📅", "Weekly": "📆", "Monthly": "🏆"}
        colors= {"Daily": TEAL,  "Weekly": PURPLE, "Monthly": SUCCESS}
        color = colors[period]
        icon  = icons[period]

        # Header
        hdr = tk.Frame(p, bg=PANEL)
        hdr.pack(fill=tk.X, padx=24, pady=(14,0))
        tk.Label(hdr, text=f"{icon}  {period} Summary",
                 font=F_TITLE, bg=PANEL, fg=TEXT_DARK).pack(side=tk.LEFT)
        mbtn(hdr, "↺ Refresh", ACCENT,
             lambda: self._sum_refresh(period), width=10).pack(side=tk.RIGHT, padx=3)
        mbtn(hdr, "📄 PDF",   DANGER,
             lambda: self._sum_export_pdf(period),  width=8).pack(side=tk.RIGHT, padx=3)
        mbtn(hdr, "📊 Excel", SUCCESS,
             lambda: self._sum_export_excel(period), width=8).pack(side=tk.RIGHT, padx=3)
        tk.Frame(p, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=24, pady=(8,0))

        # Date range label
        p._date_lbl = tk.Label(p, text="", font=F_BODY,
                                bg=PANEL, fg=TEXT_MID)
        p._date_lbl.pack(anchor="w", padx=24, pady=(6,0))

        # ── Stat cards row ────────────────────────────────────────
        cr = tk.Frame(p, bg=PANEL)
        cr.pack(fill=tk.X, padx=24, pady=8)
        p._stat_cards = {}
        for i, (key, lbl_t) in enumerate([
            ("total_sales",  f"💰 Total Sales (Rs)"),
            ("bill_count",   f"🧾 Total Bills"),
            ("units_sold",   f"💊 Units Sold"),
            ("low_stock",    f"⚠ Low Stock"),
            ("expired",      f"🗓 Expired"),
        ]):
            card = tk.Frame(cr, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
            card.grid(row=0, column=i, sticky="nsew", padx=4, ipady=6)
            cr.columnconfigure(i, weight=1)
            tk.Frame(card, bg=color, height=3).pack(fill=tk.X)
            tk.Label(card, text=lbl_t, font=F_SMALL,
                     bg=CARD_BG, fg=TEXT_MID).pack(anchor="w", padx=10, pady=(6,0))
            v = tk.Label(card, text="—", font=F_STAT, bg=CARD_BG, fg=color)
            v.pack(anchor="w", padx=10, pady=(2,8))
            p._stat_cards[key] = v

        # ── Body: chart LEFT | top medicines RIGHT ─────────────────
        body = tk.Frame(p, bg=PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0,8))
        body.columnconfigure(0, weight=6)
        body.columnconfigure(1, weight=4)
        body.rowconfigure(0, weight=1)

        # Chart area
        chart_card = tk.Frame(body, bg=CARD_BG,
                              highlightthickness=1, highlightbackground=CARD_BORDER)
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0,8))

        p._chart_title = tk.Label(chart_card,
                                   text=f"  {period} Sales Chart",
                                   font=F_HEAD, bg=CARD_BG, fg=color)
        p._chart_title.pack(anchor="w", padx=10, pady=(8,2))

        p._chart_canvas = tk.Canvas(chart_card, bg=CARD_BG,
                                     bd=0, highlightthickness=0, height=200)
        p._chart_canvas.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0,8))

        # Comparison row
        p._compare_lbl = tk.Label(chart_card, text="",
                                   font=F_BODY, bg=CARD_BG, fg=TEXT_MID)
        p._compare_lbl.pack(anchor="w", padx=10, pady=(0,8))

        # Top medicines
        right = tk.Frame(body, bg=PANEL)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        tk.Label(right, text="🏅  Top Medicines",
                 font=F_HEAD, bg=PANEL, fg=TEXT_MID).grid(
                 row=0, column=0, sticky="w", pady=(4,4))

        top_card = tk.Frame(right, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
        top_card.grid(row=1, column=0, sticky="nsew")

        p._top_tree, top_outer = self._make_tree(
            top_card, ("Medicine","Units","Revenue (Rs)"), height=14)
        top_outer.pack(fill=tk.BOTH, expand=True)
        p._top_tree.column("Medicine",     width=180)
        p._top_tree.column("Units",        width=60)
        p._top_tree.column("Revenue (Rs)", width=100)

        # Alerts row
        alert_frame = tk.Frame(p, bg=CARD_BG,
                                highlightthickness=1, highlightbackground=CARD_BORDER)
        alert_frame.pack(fill=tk.X, padx=24, pady=(0,8))
        p._alert_lbl = tk.Label(alert_frame, text="",
                                 font=F_BODY, bg=CARD_BG, fg=TEXT_MID)
        p._alert_lbl.pack(anchor="w", padx=12, pady=8)

    def _build_daily(self, p):   self._build_summary_page(p, "Daily")
    def _build_weekly(self, p):  self._build_summary_page(p, "Weekly")
    def _build_monthly(self, p): self._build_summary_page(p, "Monthly")

    def _sum_refresh(self, period):
        """Fetch real data and update the summary page."""
        from datetime import date as _d, timedelta
        today = _d.today()
        p     = self.pages[period]

        # ── Date ranges ───────────────────────────────────────────
        if period == "Daily":
            from_date  = today.isoformat()
            to_date    = today.isoformat()
            prev_from  = (today - timedelta(days=1)).isoformat()
            prev_to    = prev_from
            date_label = today.strftime("%A, %d %B %Y")
            chart_days = 1
            compare_lbl= "vs Yesterday"

        elif period == "Weekly":
            # Monday to today
            monday     = today - timedelta(days=today.weekday())
            from_date  = monday.isoformat()
            to_date    = today.isoformat()
            prev_from  = (monday - timedelta(days=7)).isoformat()
            prev_to    = (monday - timedelta(days=1)).isoformat()
            date_label = f"{monday.strftime('%d %b')} — {today.strftime('%d %b %Y')}"
            chart_days = 7
            compare_lbl= "vs Last Week"

        else:  # Monthly
            from_date  = today.replace(day=1).isoformat()
            to_date    = today.isoformat()
            if today.month == 1:
                prev_from = today.replace(year=today.year-1, month=12, day=1).isoformat()
                prev_to   = today.replace(year=today.year-1, month=12, day=31).isoformat()
            else:
                import calendar
                last_m    = today.month - 1
                last_days = calendar.monthrange(today.year, last_m)[1]
                prev_from = today.replace(month=last_m, day=1).isoformat()
                prev_to   = today.replace(month=last_m, day=last_days).isoformat()
            date_label  = today.strftime("%B %Y")
            chart_days  = today.day
            compare_lbl = "vs Last Month"

        # ── Fetch data ────────────────────────────────────────────
        data = get_summary_data(from_date, to_date)
        cur, prev, diff, pct = get_period_comparison(
            from_date, to_date, prev_from, prev_to)

        # ── Update date label ─────────────────────────────────────
        p._date_lbl.config(text=f"Period: {date_label}")

        # ── Update stat cards ─────────────────────────────────────
        p._stat_cards["total_sales"].config(text=f"{data['total_sales']:,.0f}")
        p._stat_cards["bill_count"].config( text=str(data["bill_count"]))
        p._stat_cards["units_sold"].config( text=str(data["units_sold"]))
        p._stat_cards["low_stock"].config(  text=str(data["low_stock"]))
        p._stat_cards["expired"].config(    text=str(data["expired"]))

        # ── Update comparison label ───────────────────────────────
        arrow  = "▲" if diff >= 0 else "▼"
        clr    = SUCCESS if diff >= 0 else DANGER
        p._compare_lbl.config(
            text=f"{compare_lbl}:  Rs {prev:,.0f}  →  Rs {cur:,.0f}   "
                 f"{arrow} Rs {abs(diff):,.0f}  ({pct:+.1f}%)",
            fg=clr)

        # ── Draw bar chart ────────────────────────────────────────
        colors = {"Daily": TEAL, "Weekly": PURPLE, "Monthly": SUCCESS}
        color  = colors[period]
        self._draw_summary_chart(p, data["daily_breakdown"], color, period)

        # ── Top medicines table ───────────────────────────────────
        for r in p._top_tree.get_children():
            p._top_tree.delete(r)
        for i, (med, qty, rev) in enumerate(data["top_medicines"], 1):
            medal = ["🥇","🥈","🥉"].get(i-1, f"  {i}.")
            p._top_tree.insert("", tk.END,
                values=(f"{medal} {med}", f"{qty:,}", f"{rev:,.0f}"))

        # ── Alert bar ─────────────────────────────────────────────
        alerts = []
        if data["low_stock"] > 0:
            alerts.append(f"⚠ {data['low_stock']} medicines low in stock")
        if data["expired"] > 0:
            alerts.append(f"🗓 {data['expired']} medicines expired")
        if not alerts:
            alerts.append("✅ No alerts — everything looks good!")
        p._alert_lbl.config(text="   |   ".join(alerts))

    def _draw_summary_chart(self, p, daily_data, color, period):
        """Draw bar chart on summary page canvas."""
        cv = p._chart_canvas
        cv.delete("all")
        cv.update_idletasks()
        W     = max(cv.winfo_width(), 400)
        H     = max(cv.winfo_height(), 200)
        pad_l = 62; pad_r = 12; pad_t = 16; pad_b = 36
        ch    = H - pad_t - pad_b
        cw    = W - pad_l - pad_r
        light = self._lighten(color)

        if not daily_data:
            cv.create_text(W//2, H//2, text="No data for this period",
                           font=F_BODY, fill=TEXT_MID)
            return

        values = [float(r[2]) for r in daily_data]
        labels = [r[0][5:] for r in daily_data]   # MM-DD
        # For monthly show abbreviated date, weekly show weekday
        if period == "Weekly":
            from datetime import date as _d
            labels = [_d.fromisoformat(r[0]).strftime("%a") for r in daily_data]

        max_v   = max(values) if max(values) > 0 else 1
        n       = len(values)
        bar_gap = max(4, cw // n // 5)
        bar_w   = max(6, cw // n - bar_gap)

        # Grid lines
        for tick in range(5):
            yv = max_v * tick / 4
            yp = pad_t + ch - int(ch * tick / 4)
            cv.create_line(pad_l, yp, W-pad_r, yp, fill="#e2e8f0", dash=(4,4))
            fmt = f"{yv:,.0f}" if yv < 1000 else f"{yv/1000:.1f}k"
            cv.create_text(pad_l-4, yp, text=fmt,
                           font=("Segoe UI",7), fill=TEXT_MID, anchor="e")

        # Axes
        cv.create_line(pad_l, pad_t, pad_l, pad_t+ch, fill=TEXT_MID, width=1)
        cv.create_line(pad_l, pad_t+ch, W-pad_r, pad_t+ch, fill=TEXT_MID, width=1)

        for i, (v, lbl) in enumerate(zip(values, labels)):
            slot = cw // n
            x0   = pad_l + i*slot + bar_gap//2
            x1   = x0 + bar_w
            bh   = max(2, int(ch * v / max_v)) if max_v > 0 else 2
            y0   = pad_t + ch - bh
            y1   = pad_t + ch
            # Shadow
            cv.create_rectangle(x0+2, y0+2, x1+2, y1, fill="#e2e8f0", outline="")
            # Bar
            cv.create_rectangle(x0, y0, x1, y1, fill=color, outline="")
            # Highlight
            cv.create_rectangle(x0, y0, x1, min(y0+5,y1), fill=light, outline="")
            # Value
            disp = f"{v:,.0f}" if v < 10000 else f"{v/1000:.1f}k"
            cv.create_text((x0+x1)//2, y0-3, text=disp,
                           font=("Segoe UI",7,"bold"), fill=color, anchor="s")
            # Label
            cv.create_text((x0+x1)//2, H-pad_b+5, text=lbl,
                           font=("Segoe UI",7), fill=TEXT_MID, anchor="n")

    # ── Summary exports ───────────────────────────────────────────────

    def _sum_get_data(self, period):
        from datetime import date as _d, timedelta
        import calendar
        today = _d.today()
        if period == "Daily":
            return today.isoformat(), today.isoformat(), today.strftime("%A %d %B %Y")
        elif period == "Weekly":
            monday = today - timedelta(days=today.weekday())
            return monday.isoformat(), today.isoformat(),                    f"Week of {monday.strftime('%d %b %Y')}"
        else:
            return today.replace(day=1).isoformat(), today.isoformat(),                    today.strftime("%B %Y")

    def _sum_export_excel(self, period):
        from_d, to_d, label = self._sum_get_data(period)
        data = get_summary_data(from_d, to_d)
        path = self._ask_save(f"Save {period} Summary", ".xlsx",
                               [("Excel","*.xlsx")])
        if not path: return
        hdrs = ["Medicine","Units Sold","Revenue (Rs)"]
        rows = [(m, q, round(r,2)) for m,q,r in data["top_medicines"]]
        self._export_excel(path, f"{period} Summary", hdrs, rows)
        self._open_file(path)

    def _sum_export_pdf(self, period):
        from_d, to_d, label = self._sum_get_data(period)
        data = get_summary_data(from_d, to_d)
        cur, prev, diff, pct = get_period_comparison(
            from_d, to_d,
            from_d, to_d)  # simplified
        path = self._ask_save(f"Save {period} Summary PDF", ".pdf",
                               [("PDF","*.pdf")])
        if not path: return
        hdrs = ["Medicine","Units Sold","Revenue (Rs)"]
        rows = [(m, q, round(r,2)) for m,q,r in data["top_medicines"]]
        title = (f"Pharmacy — {period} Summary  |  {label}\n"
                 f"Total Sales: Rs {data['total_sales']:,.0f}  |  "
                 f"Bills: {data['bill_count']}  |  "
                 f"Units Sold: {data['units_sold']}")
        self._export_pdf(path, title, hdrs, rows)
        self._open_file(path)

    # ── Exit with daily summary ───────────────────────────────────────

    def _exit_with_summary(self):
        """Show daily summary popup then exit."""
        self._show_daily_popup(on_close=self.root.destroy)

    def _show_daily_popup(self, on_close=None):
        """Daily summary popup — shown on Exit and checked on startup."""
        from datetime import date as _d
        today     = _d.today()
        from_date = today.isoformat()
        data      = get_summary_data(from_date, from_date)

        popup = tk.Toplevel(self.root)
        popup.title(f"Daily Summary — {today.strftime('%d %b %Y')}")
        popup.geometry("520x560")
        popup.config(bg=PANEL)
        popup.grab_set()
        popup.resizable(False, False)

        # Accent bar
        tk.Frame(popup, bg=TEAL, height=4).pack(fill=tk.X)

        # Title
        tk.Label(popup, text="📅  Daily Summary",
                 font=("Segoe UI",16,"bold"), bg=PANEL, fg=TEXT_DARK
                 ).pack(pady=(14,2))
        tk.Label(popup, text=today.strftime("%A, %d %B %Y"),
                 font=F_BODY, bg=PANEL, fg=TEXT_MID).pack()

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)

        # Stat cards
        cr = tk.Frame(popup, bg=PANEL)
        cr.pack(fill=tk.X, padx=20)
        for i, (val, lbl, clr) in enumerate([
            (f"Rs {data['total_sales']:,.0f}", "Total Sales",  SUCCESS),
            (str(data["bill_count"]),           "Bills",        TEAL),
            (str(data["units_sold"]),           "Units Sold",   ACCENT),
        ]):
            card = tk.Frame(cr, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
            card.grid(row=0, column=i, sticky="nsew", padx=4, ipady=8)
            cr.columnconfigure(i, weight=1)
            tk.Frame(card, bg=clr, height=3).pack(fill=tk.X)
            tk.Label(card, text=val, font=("Segoe UI",18,"bold"),
                     bg=CARD_BG, fg=clr).pack(pady=(8,2))
            tk.Label(card, text=lbl, font=F_SMALL,
                     bg=CARD_BG, fg=TEXT_MID).pack(pady=(0,8))

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)

        # Comparison
        cur, prev, diff, pct = get_period_comparison(
            from_date, from_date,
            (today - __import__('datetime').timedelta(days=1)).isoformat(),
            (today - __import__('datetime').timedelta(days=1)).isoformat())
        arrow = "▲" if diff >= 0 else "▼"
        clr2  = SUCCESS if diff >= 0 else DANGER
        tk.Label(popup,
                 text=f"vs Yesterday:  Rs {prev:,.0f}  →  Rs {cur:,.0f}   "
                      f"{arrow} {pct:+.1f}%",
                 font=F_BODY, bg=PANEL, fg=clr2).pack(padx=20, anchor="w")

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)

        # Top medicines
        tk.Label(popup, text="🏅  Top Medicines Today",
                 font=F_HEAD, bg=PANEL, fg=TEXT_MID).pack(anchor="w", padx=20)

        top_frame = tk.Frame(popup, bg=PANEL)
        top_frame.pack(fill=tk.X, padx=20, pady=4)
        if data["top_medicines"]:
            for i, (med, qty, rev) in enumerate(data["top_medicines"][:5], 1):
                medal = {1:"🥇",2:"🥈",3:"🥉"}.get(i, f"  {i}.")
                row = tk.Frame(top_frame, bg=CARD_BG,
                               highlightthickness=1,
                               highlightbackground=CARD_BORDER)
                row.pack(fill=tk.X, pady=1)
                tk.Label(row, text=f"  {medal}  {med}",
                         font=F_BODY, bg=CARD_BG, fg=TEXT_DARK,
                         anchor="w").pack(side=tk.LEFT, padx=8, pady=4)
                tk.Label(row, text=f"{qty} units  |  Rs {rev:,.0f}",
                         font=F_SMALL, bg=CARD_BG, fg=TEXT_MID
                         ).pack(side=tk.RIGHT, padx=8)
        else:
            tk.Label(top_frame, text="No sales today yet.",
                     font=F_BODY, bg=PANEL, fg=TEXT_LIGHT).pack(anchor="w")

        # Alerts
        if data["low_stock"] > 0 or data["expired"] > 0:
            tk.Frame(popup, bg=CARD_BORDER, height=1).pack(
                fill=tk.X, padx=20, pady=(8,4))
            alert_txt = []
            if data["low_stock"]: alert_txt.append(f"⚠ {data['low_stock']} low stock")
            if data["expired"]:   alert_txt.append(f"🗓 {data['expired']} expired")
            tk.Label(popup, text="  ".join(alert_txt),
                     font=F_BODY, bg=PANEL, fg=WARNING).pack(anchor="w", padx=20)

        # Buttons
        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)
        bf = tk.Frame(popup, bg=PANEL)
        bf.pack(pady=(0,14))

        def do_pdf():
            path = self._ask_save("Save Daily Summary", ".pdf",
                                   [("PDF","*.pdf")])
            if path:
                hdrs = ["Medicine","Units","Revenue (Rs)"]
                rows = [(m,q,round(r,2)) for m,q,r in data["top_medicines"]]
                self._export_pdf(
                    path,
                    f"Daily Summary — {today.strftime('%d %B %Y')}  |  "
                    f"Sales: Rs {data['total_sales']:,.0f}  Bills: {data['bill_count']}",
                    hdrs, rows)
                self._open_file(path)

        mbtn(bf, "📄 Export PDF", DANGER,  do_pdf,  width=14).pack(side=tk.LEFT, padx=6)
        mbtn(bf, "✓  Close",     SUCCESS,
             lambda: (popup.destroy(), on_close() if on_close else None),
             width=12).pack(side=tk.LEFT, padx=6)

    # ── Weekly popup (auto every Sunday) ─────────────────────────────

    def _check_weekly_popup(self):
        """Show weekly summary if today is Sunday and not shown yet."""
        from datetime import date as _d
        today    = _d.today()
        settings = "pharmacy_settings.txt"
        last_w   = None
        try:
            if os.path.exists(settings):
                with open(settings) as f:
                    for line in f:
                        if line.startswith("last_weekly_popup="):
                            last_w = line.strip().split("=")[1]
        except Exception: pass

        if today.weekday() == 6 and last_w != today.isoformat():  # Sunday
            self._show_weekly_popup()
            try:
                lines = []
                if os.path.exists(settings):
                    with open(settings) as f:
                        lines = [l for l in f if not l.startswith("last_weekly_popup=")]
                lines.append("last_weekly_popup=" + today.isoformat() + "\n")
                with open(settings, "w") as f: f.writelines(lines)
            except Exception: pass

    def _show_weekly_popup(self):
        from datetime import date as _d, timedelta
        today  = _d.today()
        monday = today - timedelta(days=today.weekday())
        data   = get_summary_data(monday.isoformat(), today.isoformat())
        cur, prev, diff, pct = get_period_comparison(
            monday.isoformat(), today.isoformat(),
            (monday-timedelta(7)).isoformat(),
            (monday-timedelta(1)).isoformat())

        popup = tk.Toplevel(self.root)
        popup.title("Weekly Summary")
        popup.geometry("520x480")
        popup.config(bg=PANEL)
        popup.grab_set()
        popup.resizable(False, False)

        tk.Frame(popup, bg=PURPLE, height=4).pack(fill=tk.X)
        tk.Label(popup, text="📆  Weekly Summary",
                 font=("Segoe UI",16,"bold"), bg=PANEL, fg=TEXT_DARK).pack(pady=(14,2))
        tk.Label(popup,
                 text=f"{monday.strftime('%d %b')} — {today.strftime('%d %b %Y')}",
                 font=F_BODY, bg=PANEL, fg=TEXT_MID).pack()
        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)

        cr = tk.Frame(popup, bg=PANEL)
        cr.pack(fill=tk.X, padx=20)
        for i, (val, lbl, clr) in enumerate([
            (f"Rs {data['total_sales']:,.0f}", "Total Sales",  SUCCESS),
            (str(data["bill_count"]),           "Bills",        PURPLE),
            (str(data["units_sold"]),           "Units Sold",   ACCENT),
        ]):
            card = tk.Frame(cr, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
            card.grid(row=0, column=i, sticky="nsew", padx=4, ipady=8)
            cr.columnconfigure(i, weight=1)
            tk.Frame(card, bg=clr, height=3).pack(fill=tk.X)
            tk.Label(card, text=val, font=("Segoe UI",16,"bold"),
                     bg=CARD_BG, fg=clr).pack(pady=(8,2))
            tk.Label(card, text=lbl, font=F_SMALL,
                     bg=CARD_BG, fg=TEXT_MID).pack(pady=(0,8))

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)
        arrow = "▲" if diff >= 0 else "▼"
        clr2  = SUCCESS if diff >= 0 else DANGER
        tk.Label(popup,
                 text=f"vs Last Week:  Rs {prev:,.0f}  →  Rs {cur:,.0f}   "
                      f"{arrow} {pct:+.1f}%",
                 font=F_BODY, bg=PANEL, fg=clr2).pack(padx=20, anchor="w")

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)
        tk.Label(popup, text="🏅  Top Medicines This Week",
                 font=F_HEAD, bg=PANEL, fg=TEXT_MID).pack(anchor="w", padx=20)

        for i, (med, qty, rev) in enumerate(data["top_medicines"][:5], 1):
            medal = {1:"🥇",2:"🥈",3:"🥉"}.get(i, f"  {i}.")
            row = tk.Frame(popup, bg=CARD_BG,
                           highlightthickness=1, highlightbackground=CARD_BORDER)
            row.pack(fill=tk.X, padx=20, pady=1)
            tk.Label(row, text=f"  {medal}  {med}",
                     font=F_BODY, bg=CARD_BG, fg=TEXT_DARK, anchor="w"
                     ).pack(side=tk.LEFT, padx=8, pady=4)
            tk.Label(row, text=f"{qty} units  |  Rs {rev:,.0f}",
                     font=F_SMALL, bg=CARD_BG, fg=TEXT_MID
                     ).pack(side=tk.RIGHT, padx=8)

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)
        mbtn(popup, "✓  Got It", SUCCESS, popup.destroy, width=14).pack(pady=(0,14))

    # ── Monthly popup (auto last day of month) ────────────────────────

    def _check_monthly_popup(self):
        """Show monthly summary on last day of month."""
        import calendar
        from datetime import date as _d
        today     = _d.today()
        last_day  = calendar.monthrange(today.year, today.month)[1]
        settings  = "pharmacy_settings.txt"
        last_m    = None
        try:
            if os.path.exists(settings):
                with open(settings) as f:
                    for line in f:
                        if line.startswith("last_monthly_popup="):
                            last_m = line.strip().split("=")[1]
        except Exception: pass

        month_key = today.strftime("%Y-%m")
        if today.day == last_day and last_m != month_key:
            self.root.after(2000, self._show_monthly_popup)
            try:
                lines = []
                if os.path.exists(settings):
                    with open(settings) as f:
                        lines = [l for l in f if not l.startswith("last_monthly_popup=")]
                lines.append("last_monthly_popup=" + month_key + "\n")
                with open(settings, "w") as f: f.writelines(lines)
            except Exception: pass

    def _show_monthly_popup(self):
        import calendar
        from datetime import date as _d
        today     = _d.today()
        from_date = today.replace(day=1).isoformat()
        to_date   = today.isoformat()
        if today.month == 1:
            prev_from = today.replace(year=today.year-1,month=12,day=1).isoformat()
            prev_to   = today.replace(year=today.year-1,month=12,day=31).isoformat()
        else:
            last_m    = today.month - 1
            last_days = calendar.monthrange(today.year, last_m)[1]
            prev_from = today.replace(month=last_m, day=1).isoformat()
            prev_to   = today.replace(month=last_m, day=last_days).isoformat()

        data = get_summary_data(from_date, to_date)
        cur, prev, diff, pct = get_period_comparison(
            from_date, to_date, prev_from, prev_to)

        popup = tk.Toplevel(self.root)
        popup.title(f"Monthly Closing — {today.strftime('%B %Y')}")
        popup.geometry("580x600")
        popup.config(bg=PANEL)
        popup.grab_set()
        popup.resizable(False, False)

        tk.Frame(popup, bg=SUCCESS, height=5).pack(fill=tk.X)
        tk.Label(popup, text="🏆  Monthly Closing Summary",
                 font=("Segoe UI",17,"bold"), bg=PANEL, fg=TEXT_DARK).pack(pady=(16,2))
        tk.Label(popup, text=today.strftime("%B %Y"),
                 font=("Segoe UI",12), bg=PANEL, fg=TEXT_MID).pack()
        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=10)

        # Big stats
        cr = tk.Frame(popup, bg=PANEL)
        cr.pack(fill=tk.X, padx=20)
        for i, (val, lbl, clr) in enumerate([
            (f"Rs {data['total_sales']:,.0f}", "Total Revenue", SUCCESS),
            (str(data["bill_count"]),           "Total Bills",  TEAL),
            (str(data["units_sold"]),           "Units Sold",   ACCENT),
            (str(today.day),                    "Working Days", PURPLE),
        ]):
            card = tk.Frame(cr, bg=CARD_BG,
                            highlightthickness=1, highlightbackground=CARD_BORDER)
            card.grid(row=0, column=i, sticky="nsew", padx=3, ipady=8)
            cr.columnconfigure(i, weight=1)
            tk.Frame(card, bg=clr, height=3).pack(fill=tk.X)
            tk.Label(card, text=val, font=("Segoe UI",14,"bold"),
                     bg=CARD_BG, fg=clr).pack(pady=(8,2))
            tk.Label(card, text=lbl, font=F_SMALL,
                     bg=CARD_BG, fg=TEXT_MID).pack(pady=(0,8))

        # Daily average
        avg = round(data["total_sales"] / max(today.day,1), 2)
        tk.Label(popup, text=f"📊  Daily Average:  Rs {avg:,.0f}",
                 font=F_HEAD, bg=PANEL, fg=TEXT_MID).pack(
                 anchor="w", padx=24, pady=(10,0))

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)

        # Top medicines
        tk.Label(popup, text="🏅  Top 10 Medicines This Month",
                 font=F_HEAD, bg=PANEL, fg=TEXT_MID).pack(anchor="w", padx=20)
        for i, (med, qty, rev) in enumerate(data["top_medicines"], 1):
            medal = {1:"🥇",2:"🥈",3:"🥉"}.get(i, f"  {i}.")
            row = tk.Frame(popup, bg=CARD_BG,
                           highlightthickness=1, highlightbackground=CARD_BORDER)
            row.pack(fill=tk.X, padx=20, pady=1)
            tk.Label(row, text=f"  {medal}  {med}",
                     font=F_BODY, bg=CARD_BG, fg=TEXT_DARK, anchor="w"
                     ).pack(side=tk.LEFT, padx=8, pady=3)
            tk.Label(row, text=f"{qty:,} units  |  Rs {rev:,.0f}",
                     font=F_SMALL, bg=CARD_BG, fg=TEXT_MID
                     ).pack(side=tk.RIGHT, padx=8)

        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)

        # Comparison + alerts
        arrow = "▲" if diff >= 0 else "▼"
        clr2  = SUCCESS if diff >= 0 else DANGER
        tk.Label(popup,
                 text=f"vs Last Month:  Rs {prev:,.0f}  →  Rs {cur:,.0f}   "
                      f"{arrow} {pct:+.1f}%",
                 font=F_HEAD, bg=PANEL, fg=clr2).pack(anchor="w", padx=20)

        if data["low_stock"] or data["expired"]:
            alert_txt = []
            if data["low_stock"]: alert_txt.append(f"⚠ {data['low_stock']} low stock")
            if data["expired"]:   alert_txt.append(f"🗓 {data['expired']} expired")
            tk.Label(popup, text="  ".join(alert_txt),
                     font=F_BODY, bg=PANEL, fg=WARNING).pack(anchor="w", padx=20, pady=4)

        # Buttons
        tk.Frame(popup, bg=CARD_BORDER, height=1).pack(fill=tk.X, padx=20, pady=8)
        bf = tk.Frame(popup, bg=PANEL); bf.pack(pady=(0,14))

        def do_pdf():
            path = self._ask_save("Save Monthly Summary", ".pdf",
                                   [("PDF","*.pdf")])
            if path:
                hdrs = ["Medicine","Units","Revenue (Rs)"]
                rows = [(m,q,round(r,2)) for m,q,r in data["top_medicines"]]
                self._export_pdf(
                    path,
                    f"Monthly Summary — {today.strftime('%B %Y')}  |  "
                    f"Revenue: Rs {data['total_sales']:,.0f}",
                    hdrs, rows)
                self._open_file(path)

        mbtn(bf, "📄 Export PDF",  DANGER,  do_pdf,        width=14).pack(side=tk.LEFT, padx=5)
        mbtn(bf, "📊 Full Report", ACCENT,
             lambda: (popup.destroy(), self._show_page("Monthly")),
             width=14).pack(side=tk.LEFT, padx=5)
        mbtn(bf, "✓  Close Month", SUCCESS, popup.destroy,  width=14).pack(side=tk.LEFT, padx=5)

    # ════════════════════════════════════════════════════════════════
    # EXPORT HELPERS
    # ════════════════════════════════════════════════════════════════

    # ── Generic helpers ───────────────────────────────────────────

    def _ask_save(self, title, ext, filetypes):
        """Open save dialog and return path or None."""
        path = filedialog.asksaveasfilename(
            title=title,
            defaultextension=ext,
            filetypes=filetypes + [("All Files", "*.*")],
            initialdir=os.path.expanduser("~/Desktop"),
        )
        return path if path else None

    def _export_csv(self, path, headers, rows):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(rows)

    def _export_excel(self, path, sheet_name, headers, rows, col_widths=None):
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        except ImportError:
            messagebox.showerror("Missing Library",
                "openpyxl not installed.\nRun:  pip install openpyxl")
            return
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet_name

        # Header style
        hdr_fill = PatternFill("solid", fgColor="1E293B")
        hdr_font = Font(bold=True, color="FFFFFF", size=10)
        hdr_align = Alignment(horizontal="center", vertical="center")
        thin = Side(style="thin", color="CBD5E1")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        for ci, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=ci, value=h)
            cell.fill    = hdr_fill
            cell.font    = hdr_font
            cell.alignment = hdr_align
            cell.border  = border

        # Data rows
        for ri, row in enumerate(rows, 2):
            fill_color = "F8FAFC" if ri % 2 == 0 else "FFFFFF"
            row_fill   = PatternFill("solid", fgColor=fill_color)
            for ci, val in enumerate(row, 1):
                cell = ws.cell(row=ri, column=ci, value=val)
                cell.fill   = row_fill
                cell.border = border
                cell.alignment = Alignment(vertical="center")

        # Column widths
        if col_widths:
            for ci, w in enumerate(col_widths, 1):
                ws.column_dimensions[
                    openpyxl.utils.get_column_letter(ci)].width = w
        else:
            for ci in range(1, len(headers) + 1):
                ws.column_dimensions[
                    openpyxl.utils.get_column_letter(ci)].width = 18

        ws.row_dimensions[1].height = 22
        wb.save(path)

    def _export_pdf(self, path, title, headers, rows, col_widths=None):
        try:
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib import colors
            from reportlab.lib.units import cm
            from reportlab.platypus import (SimpleDocTemplate, Table,
                                            TableStyle, Paragraph, Spacer)
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        except ImportError:
            messagebox.showerror("Missing Library",
                "reportlab not installed.\nRun:  pip install reportlab")
            return

        doc  = SimpleDocTemplate(path, pagesize=landscape(A4),
                                  leftMargin=1.5*cm, rightMargin=1.5*cm,
                                  topMargin=1.5*cm, bottomMargin=1.5*cm)
        styles = getSampleStyleSheet()

        # Title
        title_style = ParagraphStyle("T", fontSize=14, fontName="Helvetica-Bold",
                                      textColor=colors.HexColor("#0f172a"),
                                      spaceAfter=6)
        sub_style   = ParagraphStyle("S", fontSize=8, fontName="Helvetica",
                                      textColor=colors.HexColor("#64748b"),
                                      spaceAfter=12)
        elements = [
            Paragraph(title, title_style),
            Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d  %I:%M %p')}",
                      sub_style),
        ]

        # Table data
        data = [headers] + [[str(c) for c in r] for r in rows]
        n_cols = len(headers)
        if col_widths:
            cw = [w * cm for w in col_widths]
        else:
            page_w = landscape(A4)[0] - 3 * cm
            cw = [page_w / n_cols] * n_cols

        tbl = Table(data, colWidths=cw, repeatRows=1)
        tbl.setStyle(TableStyle([
            # Header
            ("BACKGROUND",  (0,0), (-1,0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR",   (0,0), (-1,0), colors.white),
            ("FONTNAME",    (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",    (0,0), (-1,0), 9),
            ("ALIGN",       (0,0), (-1,0), "CENTER"),
            ("BOTTOMPADDING",(0,0),(-1,0), 8),
            ("TOPPADDING",  (0,0), (-1,0), 8),
            # Data rows
            ("FONTNAME",    (0,1), (-1,-1), "Helvetica"),
            ("FONTSIZE",    (0,1), (-1,-1), 8),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),
             [colors.HexColor("#f8fafc"), colors.white]),
            ("GRID",        (0,0), (-1,-1), 0.4, colors.HexColor("#e2e8f0")),
            ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
            ("TOPPADDING",  (0,1), (-1,-1), 5),
            ("BOTTOMPADDING",(0,1),(-1,-1), 5),
        ]))
        elements.append(tbl)
        doc.build(elements)

    def _open_file(self, path):
        """Open exported file in default app."""
        try:
            os.startfile(path)
        except Exception:
            messagebox.showinfo("Saved", f"File saved:\n{path}")

    # ── REPORTS exports ───────────────────────────────────────────

    def _rep_rows(self):
        """Get current report table data."""
        rows = []
        today = date.today().isoformat()
        for row in get_medicines():
            sell  = float(row[3])
            purch = float(row[6]) if len(row) > 6 else 0
            stock = int(row[4])
            prof  = round(sell - purch, 2)
            pct   = round((prof/sell*100),1) if sell > 0 else 0
            s_val = round(sell * stock, 2)
            rows.append((row[0], row[1], row[2],
                         purch, sell, prof, f"{pct:.1f}%",
                         stock, s_val, row[5]))
        return rows

    def _rep_export_csv(self):
        path = self._ask_save("Save Inventory as CSV", ".csv",
                               [("CSV Files", "*.csv")])
        if not path: return
        hdrs = ["ID","Name","Category","Purchase","Selling",
                "Profit Rs","Profit %","Stock","Stock Value","Expiry"]
        self._export_csv(path, hdrs, self._rep_rows())
        self._open_file(path)

    def _rep_export_excel(self):
        path = self._ask_save("Save Inventory as Excel", ".xlsx",
                               [("Excel Files", "*.xlsx")])
        if not path: return
        hdrs = ["ID","Name","Category","Purchase","Selling",
                "Profit Rs","Profit %","Stock","Stock Value","Expiry"]
        self._export_excel(path, "Inventory", hdrs, self._rep_rows(),
                           col_widths=[5,22,12,10,10,10,9,7,12,13])
        self._open_file(path)

    def _rep_export_pdf(self):
        path = self._ask_save("Save Inventory as PDF", ".pdf",
                               [("PDF Files", "*.pdf")])
        if not path: return
        hdrs = ["ID","Name","Category","Purchase","Selling",
                "Profit Rs","Profit %","Stock","Stock Value","Expiry"]
        self._export_pdf(path, "Pharmacy — Inventory Report", hdrs,
                         self._rep_rows(),
                         col_widths=[1,4.5,2.8,2,2,2,1.8,1.5,2.5,2.5])
        self._open_file(path)

    def _rep_export_csv(self):
        path = self._ask_save("Save Inventory as CSV", ".csv",
                               [("CSV Files", "*.csv")])
        if not path: return
        hdrs = ["ID","Name","Category","Purchase Rs","Selling Rs",
                "Profit Rs","Margin%","Stock","Value Rs","Expiry"]
        self._export_csv(path, hdrs, self._rep_rows())
        self._open_file(path)

    def _rep_export_excel(self):
        path = self._ask_save("Save Inventory as Excel", ".xlsx",
                               [("Excel Files", "*.xlsx")])
        if not path: return
        hdrs = ["ID","Name","Category","Purchase Rs","Selling Rs",
                "Profit Rs","Margin%","Stock","Value Rs","Expiry"]
        self._export_excel(path, "Inventory", hdrs, self._rep_rows(),
                           col_widths=[5,22,12,10,10,9,8,7,10,13])
        self._open_file(path)

    def _rep_export_pdf(self):
        path = self._ask_save("Save Inventory as PDF", ".pdf",
                               [("PDF Files", "*.pdf")])
        if not path: return
        hdrs = ["ID","Name","Category","Purchase","Selling",
                "Profit","Margin%","Stock","Value","Expiry"]
        self._export_pdf(path, "Pharmacy — Full Inventory Report", hdrs,
                         self._rep_rows(),
                         col_widths=[1,4.5,2.5,2,2,2,1.5,1.5,2,2.5])
        self._open_file(path)

    # ── BILL HISTORY exports ──────────────────────────────────────

    def _bh_rows(self):
        rows = []
        d    = self.bh_date_var.get().strip()
        for b in get_bills(d if d else None):
            rows.append((b[0], b[1], b[2], b[3], f"{b[4]:.2f}"))
        return rows

    def _bh_export_csv(self):
        path = self._ask_save("Save Bills as CSV", ".csv",
                               [("CSV Files","*.csv")])
        if not path: return
        hdrs = ["Bill#","Date","Time","Customer","Total (Rs)"]
        self._export_csv(path, hdrs, self._bh_rows())
        self._open_file(path)

    def _bh_export_excel(self):
        path = self._ask_save("Save Bills as Excel", ".xlsx",
                               [("Excel Files","*.xlsx")])
        if not path: return
        hdrs = ["Bill#","Date","Time","Customer","Total (Rs)"]
        self._export_excel(path, "Bills", hdrs, self._bh_rows(),
                           col_widths=[7,13,10,20,13])
        self._open_file(path)

    def _bh_export_pdf(self):
        path = self._ask_save("Save Bills as PDF", ".pdf",
                               [("PDF Files","*.pdf")])
        if not path: return
        hdrs = ["Bill#","Date","Time","Customer","Total (Rs)"]
        self._export_pdf(path, "Pharmacy — Bill History", hdrs,
                         self._bh_rows(),
                         col_widths=[2,3.5,3,5.5,3.5])
        self._open_file(path)

    # ── SUPPLIERS exports ─────────────────────────────────────────

    def _sup_rows(self):
        return [(r[0],r[1],r[2],r[3],r[4],r[5]) for r in get_suppliers()]

    def _sup_export_csv(self):
        path = self._ask_save("Save Suppliers as CSV", ".csv",
                               [("CSV Files","*.csv")])
        if not path: return
        hdrs = ["ID","Name","Company","Phone","Email","Address"]
        self._export_csv(path, hdrs, self._sup_rows())
        self._open_file(path)

    def _sup_export_excel(self):
        path = self._ask_save("Save Suppliers as Excel", ".xlsx",
                               [("Excel Files","*.xlsx")])
        if not path: return
        hdrs = ["ID","Name","Company","Phone","Email","Address"]
        self._export_excel(path, "Suppliers", hdrs, self._sup_rows(),
                           col_widths=[5,18,20,14,22,22])
        self._open_file(path)

    def _sup_export_pdf(self):
        path = self._ask_save("Save Suppliers as PDF", ".pdf",
                               [("PDF Files","*.pdf")])
        if not path: return
        hdrs = ["ID","Name","Company","Phone","Email","Address"]
        self._export_pdf(path, "Pharmacy — Suppliers List", hdrs,
                         self._sup_rows(),
                         col_widths=[1.2,4,5,3.5,5,5])
        self._open_file(path)

    # ── Tree factory ───────────────────────────────────────────────
    def _make_tree(self, parent, columns, height=10):
        outer = tk.Frame(parent, bg="#cbd5e1", bd=1, relief=tk.FLAT)
        vsb = ttk.Scrollbar(outer, orient="vertical")
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb = ttk.Scrollbar(outer, orient="horizontal")
        hsb.pack(side=tk.BOTTOM, fill=tk.X)

        tree = ttk.Treeview(outer, columns=columns, show="headings",
                            height=height, style="W.Treeview",
                            yscrollcommand=vsb.set,
                            xscrollcommand=hsb.set)
        vsb.configure(command=tree.yview)
        hsb.configure(command=tree.xview)

        for col in columns:
            tree.heading(col, text=col, anchor="w")
            tree.column(col, anchor="w", minwidth=40, stretch=True)

        # Draw column separator lines using tags
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        return tree, outer

    def _tree_sort(self, tree, col, reverse):
        """Click column heading to sort ascending/descending."""
        try:
            data = [(tree.set(k, col), k) for k in tree.get_children("")]
            try:
                data.sort(
                    key=lambda x: float(
                        x[0].replace("%","").replace(",","")
                            .replace("Rs","").strip() or 0),
                    reverse=reverse)
            except Exception:
                data.sort(key=lambda x: str(x[0]).lower(), reverse=reverse)
            for i, (_, k) in enumerate(data):
                tree.move(k, "", i)
            tree.heading(col,
                command=lambda c=col: self._tree_sort(tree, c, not reverse))
        except Exception:
            pass


# ── Entry point ────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        root = tk.Tk()
        app  = PharmacyApp(root)
        root.mainloop()
    except Exception as e:
        logging.error("FATAL ERROR IN MAINLOOP", exc_info=True)
        # Show user-friendly error with log path
        try:
            import tkinter.messagebox as _mb
            _mb.showerror(
                "Software Error",
                f"An unexpected error occurred.\n\n"
                f"Error: {str(e)}\n\n"
                f"Error details saved to:\n{_log_path}\n\n"
                f"Please send error_log.txt to your software provider."
            )
        except Exception:
            pass
        raise