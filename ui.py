"""
COWD Water Billing: Tkinter sidebar GUI (theme + App class).
Started from main.py. Billing logic is in billing.py and rates are in rates.py.
"""

import csv
import tkinter as tk
import traceback
from datetime import date
from tkinter import filedialog, messagebox, ttk

import storage
from billing import (MAIN_AREA, MONTH_NAMES, ONGOING, OUTSIDE_AREA, SERVICE_AREAS, ZERO, Customer,
                     Meter, Records, Tariff, describe, month, number, parse_brackets, parse_label,
                     peso, period_label, required)
from rates import CLASSIFICATIONS, METER_SIZES, seed_tariffs, source_name

# ---------------------------------------------------------------- theme
BG, SIDE, CARD, CARD2 = "#0d1626", "#0f1b30", "#1a2744", "#22345a"
ACCENT, TEXT, MUTED = "#4dd9ee", "#e8eefc", "#8fa3c7"
FONT = "Segoe UI"
PAGES = ["Dashboard", "Customers & Meters", "Tariffs",
         "Readings & Billing", "Payments & History", "Reports"]
PILL = {"Unpaid": "#ff8fb1", "Partial": "#ffd166", "Paid": "#7be0a3"}


def apply_theme(root):
    root.configure(bg=BG)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=CARD, foreground=TEXT, fieldbackground=BG, font=(FONT, 10))
    s.configure("Page.TFrame", background=BG)
    s.configure("Card.TFrame", background=CARD)
    s.configure("Card2.TFrame", background=CARD2)
    s.configure("Side.TFrame", background=SIDE)
    s.configure("Page.TLabel", background=BG)
    s.configure("Title.TLabel", background=BG, font=(FONT, 22, "bold"))
    s.configure("H2.TLabel", font=(FONT, 14, "bold"))
    s.configure("Muted.TLabel", foreground=MUTED)
    s.configure("TButton", background=CARD2, foreground=TEXT, padding=(14, 7), borderwidth=0)
    s.map("TButton", background=[("active", "#2d4472"), ("disabled", CARD)],
          foreground=[("disabled", MUTED)])
    s.configure("Accent.TButton", background=ACCENT, foreground="#06202a", font=(FONT, 10, "bold"))
    s.map("Accent.TButton", background=[("active", "#7fe6f5"), ("disabled", CARD2)])
    s.configure("Nav.TButton", background=SIDE, anchor="w", padding=(14, 10), borderwidth=0)
    s.configure("NavActive.TButton", background=CARD2, anchor="w", padding=(14, 10), borderwidth=0)
    s.map("Nav.TButton", background=[("active", CARD)])
    s.map("NavActive.TButton", background=[("active", CARD2)])
    s.configure("Treeview", background=CARD, fieldbackground=CARD, rowheight=30, borderwidth=0)
    s.configure("Treeview.Heading", background=CARD2, foreground=TEXT, font=(FONT, 10, "bold"))
    s.map("Treeview.Heading", background=[("active", "#2d4472"), ("pressed", "#2d4472")],
          foreground=[("active", TEXT), ("pressed", TEXT)])
    s.map("Treeview", background=[("selected", CARD2)], foreground=[("selected", TEXT)])
    s.configure("TEntry", fieldbackground=BG, foreground=TEXT, insertcolor=TEXT, bordercolor=CARD2, padding=5)
    s.configure("TCombobox", fieldbackground=BG, background=CARD2, foreground=TEXT,
                arrowcolor=TEXT, bordercolor=CARD2, padding=5)
    s.map("TCombobox", fieldbackground=[("readonly", BG)], foreground=[("readonly", TEXT)],
          selectbackground=[("readonly", BG)], selectforeground=[("readonly", TEXT)])
    s.map("TCombobox", background=[("active", "#2d4472"), ("pressed", "#2d4472")])
    s.configure("Vertical.TScrollbar", background=CARD2, troughcolor=BG, bordercolor=BG,
                lightcolor=CARD2, darkcolor=CARD2, arrowcolor=TEXT)
    s.configure("Horizontal.TScrollbar", background=CARD2, troughcolor=BG, bordercolor=BG,
                lightcolor=CARD2, darkcolor=CARD2, arrowcolor=TEXT)
    for name in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        s.map(name, background=[("active", "#3a5a96"), ("pressed", "#3a5a96")],
              lightcolor=[("active", "#3a5a96"), ("pressed", "#3a5a96")],
              darkcolor=[("active", "#3a5a96"), ("pressed", "#3a5a96")],
              arrowcolor=[("active", TEXT), ("pressed", TEXT)])
    root.option_add("*TCombobox*Listbox.background", BG)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", CARD2)


# ---------------------------------------------------------------- month picker
class MonthPicker:
    """Month dropdown plus a year box. The year box is editable, so any year can be typed."""

    def __init__(self, parent):
        self.month = tk.StringVar()
        self.year = tk.StringVar()
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x")
        ttk.Combobox(row, textvariable=self.month, values=MONTH_NAMES, state="readonly",
                     width=14).pack(side="left", fill="x", expand=True)
        self.year_box = ttk.Combobox(row, textvariable=self.year, width=7)
        self.year_box.pack(side="left", padx=(8, 0))

    def value(self):
        """'YYYY-MM', or '' when both boxes are blank."""
        name, year = self.month.get().strip(), self.year.get().strip()
        if not name and not year:
            return ""
        if name not in MONTH_NAMES or not (year.isdigit() and len(year) == 4):
            raise ValueError("Choose a month and enter a four-digit year.")
        return month(f"{year}-{MONTH_NAMES.index(name) + 1:02d}")

    def set(self, period):
        """Show a 'YYYY-MM' period; '' clears both boxes."""
        year, _, number_ = period.partition("-")
        self.year.set(year)
        self.month.set(MONTH_NAMES[int(number_) - 1] if number_ else "")

    def set_years(self, years):
        self.year_box["values"] = years


# ---------------------------------------------------------------- application
class App:
    def __init__(self, root):
        self.root = root
        root.report_callback_exception = self.unexpected_error
        self.records = self.load_records()
        root.title("COWD Water Billing | Desktop")
        root.geometry("1280x780")
        root.minsize(1100, 680)
        apply_theme(root)

        side = ttk.Frame(root, style="Side.TFrame", width=236)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.label(side, "COWD", SIDE, font=(FONT, 24, "bold"), foreground=ACCENT).pack(anchor="w", padx=24, pady=(20, 0))
        self.label(side, "Water Billing", SIDE, foreground=MUTED).pack(anchor="w", padx=24, pady=(0, 24))
        self.main = ttk.Frame(root, style="Page.TFrame")
        self.main.pack(side="left", fill="both", expand=True)
        self.status = tk.StringVar(value="Changes are saved automatically to cowd_data.json.")
        ttk.Label(self.main, textvariable=self.status, style="Page.TLabel").pack(side="bottom", anchor="w", padx=28, pady=8)

        self.pages, self.nav = {}, {}
        for name in PAGES:
            self.nav[name] = ttk.Button(side, text=name, style="Nav.TButton",
                                        command=lambda n=name: self.show(n))
            self.nav[name].pack(fill="x", padx=14, pady=2)
            self.pages[name] = ttk.Frame(self.main, style="Page.TFrame")
        self.label(side, "CS112 academic simulation", SIDE, foreground=MUTED,
                   font=(FONT, 8)).pack(side="bottom", anchor="w", padx=20, pady=14)

        self.build_dashboard(self.pages["Dashboard"])
        self.build_customers(self.pages["Customers & Meters"])
        self.build_tariffs(self.pages["Tariffs"])
        self.build_readings(self.pages["Readings & Billing"])
        self.build_history(self.pages["Payments & History"])
        self.build_reports(self.pages["Reports"])
        self.show("Dashboard")

    def unexpected_error(self, kind, value, trace):
        """Show errors that no screen expected, instead of failing silently in the console."""
        traceback.print_exception(kind, value, trace)
        messagebox.showerror("Unexpected error",
                             f"Something went wrong:\n{value!r}\n\n"
                             "Please note what you were doing and tell the group.", parent=self.root)

    # ---- saving and loading
    def load_records(self):
        """Open the JSON save file, or start fresh with the built-in rates."""
        records = None
        try:
            records = storage.load(storage.SAVE_PATH)
        except ValueError as error:
            kept = storage.set_aside(storage.SAVE_PATH)
            messagebox.showwarning("Save file not loaded",
                                   f"{error}\n\nStarting with empty records."
                                   + (f"\nThe old file was kept as {kept}." if kept else ""),
                                   parent=self.root)
        except OSError as error:
            messagebox.showwarning("Save file not loaded",
                                   f"Could not read the save file:\n{error}\n\n"
                                   "Starting with empty records.", parent=self.root)
        if records is None:
            records = Records()
            seed_tariffs(records)
        return records

    def persist(self):
        try:
            storage.save(self.records, storage.SAVE_PATH)
        except OSError as error:
            messagebox.showerror("Could not save data",
                                 f"Your changes are in memory but not on disk:\n{error}",
                                 parent=self.root)

    def year_choices(self):
        """This year and five ahead, plus any year a bill or tariff already uses."""
        this_year = date.today().year
        years = set(range(this_year, this_year + 6))
        periods = [bill.period for bill in self.records.bills]
        for tariff in self.records.tariffs:
            periods.append(tariff.start)
            if tariff.end != ONGOING:
                periods.append(tariff.end)
        years.update(int(period[:4]) for period in periods)
        return [str(year) for year in sorted(years)]

    # ---- shell helpers
    def show(self, name):
        for n, page in self.pages.items():
            page.pack_forget()
            self.nav[n].configure(style="Nav.TButton")
        self.pages[name].pack(fill="both", expand=True, padx=28)
        self.nav[name].configure(style="NavActive.TButton")
        self.refresh()

    def header(self, page, title):
        ttk.Label(page, text=title, style="Title.TLabel").pack(anchor="w", pady=(14, 0))
        ttk.Label(page, text="Academic simulation only – not an official utility billing system.",
                  style="Page.TLabel", foreground=MUTED).pack(anchor="w", pady=(0, 12))

    def label(self, parent, text, bg=CARD, **options):
        return ttk.Label(parent, text=text, background=bg, **options)

    def card(self, parent, style="Card.TFrame", **pack):
        frame = ttk.Frame(parent, style=style, padding=16)
        frame.pack(**pack)
        return frame

    def entry(self, parent, label, initial=""):
        self.label(parent, label).pack(anchor="w", pady=(8, 2))
        var = tk.StringVar(value=initial)
        widget = ttk.Entry(parent, textvariable=var, width=34)
        widget.pack(fill="x")
        return var, widget

    def combo(self, parent, label, values, initial=""):
        self.label(parent, label).pack(anchor="w", pady=(8, 2))
        var = tk.StringVar(value=initial)
        widget = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=32)
        widget.pack(fill="x")
        return var, widget

    def modal(self, title):
        top = tk.Toplevel(self.root)
        top.title(title)
        top.configure(bg=CARD)
        top.transient(self.root)
        top.resizable(False, False)
        body = ttk.Frame(top, style="Card.TFrame", padding=20)
        body.pack()
        top.wait_visibility()
        top.grab_set()
        return top, body

    def run(self, action):
        try:
            message = action()
        except (ValueError, OSError, csv.Error) as error:
            messagebox.showerror("Check this action", str(error), parent=self.root)
        else:
            if message:
                self.status.set(message)

    def table(self, parent, columns, height=8):
        frame = ttk.Frame(parent, style="Card.TFrame")
        frame.pack(fill="both", expand=True, pady=4)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height, selectmode="browse")
        for label in columns:
            tree.heading(label, text=label)
            tree.column(label, width=105, minwidth=65)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        return tree

    def rows(self, table, rows):
        selected = table.selection()
        table.delete(*table.get_children())
        for key, values in rows:
            table.insert("", "end", iid=key, values=values)
        if selected and table.exists(selected[0]):
            table.selection_set(selected[0])

    def selected(self, table, label):
        selection = table.selection()
        if not selection:
            raise ValueError(f"Select {label} from the table.")
        return selection[0]

    @staticmethod
    def account_of(label):
        """Combobox text is 'Name · ACCOUNT'; 'All customers' or blank means no filter."""
        if not label or label == "All customers":
            return ""
        return label.split("·")[-1].strip().upper()

    # ---- dashboard
    def build_dashboard(self, page):
        self.header(page, "Dashboard")
        row = ttk.Frame(page, style="Page.TFrame")
        row.pack(fill="x")
        self.stats = {}
        for title in ["Active customers", "Water billed", "Total billed", "Collections", "Outstanding",
                      "Credit held"]:
            box = ttk.Frame(row, style="Card.TFrame", padding=12)
            box.pack(side="left", fill="x", expand=True, padx=(0, 8))
            self.label(box, title, foreground=MUTED).pack(anchor="w")
            var = tk.StringVar(value="0")
            self.label(box, "", textvariable=var, font=(FONT, 14, "bold"), foreground=ACCENT).pack(anchor="w", pady=(6, 0))
            self.stats[title] = var
        tip = self.card(page, fill="x", pady=16)
        self.label(tip, "Practice example", style="H2.TLabel").pack(anchor="w")
        self.label(tip, "Adds four fictional accounts (Residential, Government and Commercial in the Main Service Area,\n"
                        "plus one Residential Outside Main Service Area with ½-inch meters\n"
                        "and fills the billing form with the guide's 100 → 145 m³ example.",
                   foreground=MUTED).pack(anchor="w", pady=6)
        ttk.Button(tip, text="Load practice example", style="Accent.TButton",
                   command=lambda: self.run(self.practice)).pack(anchor="w")

    def practice(self):
        if self.records.customers:
            raise ValueError("Load the practice example in an empty session.")
        for number_, (klass, name, area) in enumerate([
                ("Residential", "Sample Resident", MAIN_AREA),
                ("Government", "Sample Office", MAIN_AREA),
                ("Commercial", "Sample Shop", MAIN_AREA),
                ("Residential", "Sample Subdivision Resident", OUTSIDE_AREA)], start=1):
            customer = Customer(f"DEMO-{number_:03d}", name, klass,
                                "Retail store" if klass == "Commercial" else "N/A", area)
            customer.meter = Meter(f"DEMO-M{number_}", "1/2 inch")
            self.records.customers.append(customer)
        self.persist()
        self.refresh()
        self.r_account.set("Sample Resident · DEMO-001")
        self.r_month.set("2026-11")
        self.r_prev.set("100")
        self.r_curr.set("145")
        self.show("Readings & Billing")
        return "Practice loaded. Click Compute preview to try the 45 m³ example."

    # ---- customers
    def build_customers(self, page):
        self.header(page, "Customers & Meters")
        box = self.card(page, fill="both", expand=True)
        top = ttk.Frame(box, style="Card.TFrame")
        top.pack(fill="x")
        self.label(top, "Customer directory", style="H2.TLabel").pack(side="left")
        ttk.Button(top, text="Add customer", style="Accent.TButton",
                   command=lambda: self.run(self.customer_dialog)).pack(side="right")
        bar = ttk.Frame(box, style="Card2.TFrame", padding=10)
        bar.pack(fill="x", pady=10)
        self.search = tk.StringVar()
        self.label(bar, "Name or account ID", CARD2).pack(side="left", padx=(0, 8))
        ttk.Entry(bar, textvariable=self.search, width=28).pack(side="left")
        ttk.Button(bar, text="Search", command=self.refresh_customers).pack(side="left", padx=8)
        self.customer_table = self.table(box, ["Account", "Name", "Classification", "Service area",
                                               "Business type", "Meter", "Size", "Status"], height=16)
        self.customer_table.column("Service area", width=150)
        foot = ttk.Frame(box, style="Card2.TFrame", padding=8)
        foot.pack(fill="x", pady=(8, 0))
        self.hint = self.label(foot, "Select a customer to manage their account.", CARD2, foreground=MUTED)
        self.hint.pack(side="left")
        self.btn_deactivate = ttk.Button(foot, text="Remove / deactivate", state="disabled",
                                         command=lambda: self.run(self.deactivate))
        self.btn_deactivate.pack(side="right")
        self.btn_edit = ttk.Button(foot, text="Edit customer", state="disabled",
                                   command=lambda: self.run(lambda: self.customer_dialog(self.chosen_customer())))
        self.btn_edit.pack(side="right", padx=8)
        self.customer_table.bind("<<TreeviewSelect>>", self.customer_selected)
        self.customer_table.bind("<Double-1>", self.customer_double_click)

    def customer_double_click(self, event):
        """Double-clicking a row opens it for editing (a click on the heading does nothing)."""
        if self.customer_table.identify_row(event.y):
            self.run(lambda: self.customer_dialog(self.chosen_customer()))

    def chosen_customer(self):
        return self.records.customer(self.selected(self.customer_table, "a customer"))

    def customer_selected(self, event=None):
        selection = self.customer_table.selection()
        state = "normal" if selection else "disabled"
        self.btn_edit.configure(state=state)
        self.btn_deactivate.configure(state=state)
        if selection:
            customer = self.records.customer(selection[0])
            self.hint.configure(text=f"Selected: {customer.account} · {customer.name}")
        else:
            self.hint.configure(text="Select a customer to manage their account.")

    def customer_details(self, account, name, classification, area, business, meter_id, size, existing=None):
        required(name, "a customer name")
        required(classification, "a classification")
        if area not in SERVICE_AREAS:
            raise ValueError("Choose a service area.")
        for tariff in self.records.tariffs:
            if tariff.classification.casefold() == classification.casefold():
                classification = tariff.classification
                break
        else:
            raise ValueError("Add a tariff for that classification first.")
        meter = None
        if meter_id or size:
            required(meter_id, "a meter ID")
            required(size, "a meter size")
            if not any(t.area == area and t.size == size for t in self.records.tariffs):
                raise ValueError(f"The {area} has no rates for a {size} meter.")
            meter_id = meter_id.upper()
            for customer in self.records.customers:
                if customer is not existing and customer.meter and customer.meter.meter_id == meter_id:
                    raise ValueError("That meter ID is already assigned.")
            meter = Meter(meter_id, size)
        return account.upper(), name, classification, area, business or "N/A", meter

    def customer_dialog(self, existing=None):
        top, form = self.modal("Edit customer" if existing else "Add customer")
        self.label(form, "Edit customer" if existing else "Add customer", style="H2.TLabel").pack(anchor="w")
        meter = existing.meter if existing else None
        classes = list(dict.fromkeys(t.classification for t in self.records.tariffs))
        account, account_box = self.entry(form, "Account ID", existing.account if existing else "")
        name, _ = self.entry(form, "Customer name", existing.name if existing else "")
        klass, _ = self.combo(form, "Tariff classification", classes, existing.classification if existing else "")
        area, _ = self.combo(form, "Service area", SERVICE_AREAS, existing.area if existing else MAIN_AREA)
        business, _ = self.entry(form, "Business type (blank for N/A)",
                                 "" if not existing or existing.business == "N/A" else existing.business)
        meter_id, _ = self.entry(form, "Meter ID", meter.meter_id if meter else "")
        size, size_box = self.combo(form, "Meter size", [], meter.size if meter else "")

        def sync_sizes(*_):
            """Offer only the meter sizes that the chosen service area has rates for."""
            sizes = list(dict.fromkeys(t.size for t in self.records.tariffs if t.area == area.get()))
            size_box["values"] = sizes
            if size.get() not in sizes:
                size.set("")
        area.trace_add("write", sync_sizes)
        sync_sizes()
        if existing:
            account_box.configure(state="disabled")      # account IDs stay fixed

        def save():
            values = [v.get().strip() for v in (account, name, klass, area, business, meter_id, size)]
            if existing:
                new = self.customer_details(*values, existing=existing)
                if not existing.active:
                    raise ValueError("This account is inactive.")
                (existing.name, existing.classification, existing.area,
                 existing.business, existing.meter) = new[1:]
                message = f"Updated {existing.account}."
            else:
                new = self.customer_details(*values)
                required(new[0], "an account ID")
                if any(c.account == new[0] for c in self.records.customers):
                    raise ValueError("That account ID already exists.")
                customer = Customer(new[0], new[1], new[2], new[4], new[3])
                customer.meter = new[5]
                self.records.customers.append(customer)
                message = f"Added {new[0]}."
            top.destroy()
            self.persist()
            self.refresh()
            return message
        bar = ttk.Frame(form, style="Card.TFrame")
        bar.pack(fill="x", pady=(14, 0))
        ttk.Button(bar, text="Cancel", command=top.destroy).pack(side="left")
        ttk.Button(bar, text="Save", style="Accent.TButton", command=lambda: self.run(save)).pack(side="right")

    def deactivate(self):
        customer = self.chosen_customer()
        if not messagebox.askyesno("Deactivate", f"Deactivate {customer.account}? Billing history is kept.",
                                   parent=self.root):
            return None
        customer.active = False
        self.persist()
        self.refresh()
        return f"Deactivated {customer.account}. Billing history is still available."

    def refresh_customers(self):
        query = self.search.get().strip().casefold()
        rows = []
        for c in self.records.customers:
            if query in c.account.casefold() or query in c.name.casefold():
                rows.append((c.account, (c.account, c.name, c.classification, c.area, c.business,
                                         c.meter.meter_id if c.meter else "", c.meter.size if c.meter else "",
                                         "Active" if c.active else "Inactive")))
        self.rows(self.customer_table, rows)
        self.customer_selected()

    # ---- tariffs
    def build_tariffs(self, page):
        self.header(page, "Tariffs")
        box = self.card(page, fill="both", expand=True)
        top = ttk.Frame(box, style="Card.TFrame")
        top.pack(fill="x")
        self.label(top, "Rate schedules", style="H2.TLabel").pack(side="left")
        ttk.Button(top, text="Add tariff", style="Accent.TButton",
                   command=lambda: self.run(self.tariff_dialog)).pack(side="right")
        self.tariff_table = self.table(box, ["Service area", "Classification", "Meter size", "From",
                                             "Through", "Minimum", "Source"], height=16)
        self.tariff_table.column("Service area", width=150)
        self.tariff_table.column("Source", width=260)
        self.tariff_table.bind("<<TreeviewSelect>>", self.tariff_selected)
        self.tariff_table.bind("<Double-1>", self.tariff_double_click)
        foot = ttk.Frame(box, style="Card2.TFrame", padding=8)
        foot.pack(fill="x", pady=(8, 0))
        self.tariff_hint = self.label(foot, "Select a rate schedule to see its brackets.", CARD2, foreground=MUTED)
        self.tariff_hint.pack(side="left")
        self.btn_tariff = ttk.Button(foot, text="Edit tariff", state="disabled",
                                     command=lambda: self.run(lambda: self.tariff_dialog(self.chosen_tariff())))
        self.btn_tariff.pack(side="right")
        self.btn_remove_tariff = ttk.Button(foot, text="Remove tariff", state="disabled",
                                            command=lambda: self.run(self.remove_tariff))
        self.btn_remove_tariff.pack(side="right", padx=8)

    def chosen_tariff(self):
        return self.records.tariffs[int(self.selected(self.tariff_table, "a rate schedule"))]

    def tariff_selected(self, event=None):
        selection = self.tariff_table.selection()
        self.btn_tariff.configure(state="normal" if selection else "disabled")
        self.btn_remove_tariff.configure(state="normal" if selection else "disabled")
        if selection:
            t = self.records.tariffs[int(selection[0])]
            self.tariff_hint.configure(
                text=f"{t.area} · {t.classification} · {t.size}: min {peso(t.minimum)} covers {t.included:f} m³ · "
                     f"brackets {describe(t)}")
        else:
            self.tariff_hint.configure(text="Select a rate schedule to see its brackets.")

    def tariff_double_click(self, event):
        """Double-clicking a row opens it for editing (a click on the heading does nothing)."""
        if self.tariff_table.identify_row(event.y):
            self.run(lambda: self.tariff_dialog(self.chosen_tariff()))

    def remove_tariff(self):
        tariff = self.chosen_tariff()
        if not messagebox.askyesno(
                "Remove tariff",
                f"Remove the {tariff.area} · {tariff.classification} · {tariff.size} rate schedule "
                f"({tariff.start} to {'ongoing' if tariff.end == ONGOING else tariff.end})?\n\n"
                "Saved bills keep their original rates. Customers cannot be billed for those months "
                "until another tariff covers them.", parent=self.root):
            return None
        self.records.remove_tariff(tariff)
        self.persist()
        self.refresh()
        return "Tariff removed. Saved bills keep their original rates."

    def tariff_dialog(self, existing=None):
        top, form = self.modal("Edit tariff" if existing else "Add tariff")
        self.label(form, "Edit tariff" if existing else "Add tariff", style="H2.TLabel").pack(anchor="w")
        t = existing
        # the standard choices, plus anything already used in a saved tariff
        classes = list(CLASSIFICATIONS) + sorted(
            {x.classification for x in self.records.tariffs} - set(CLASSIFICATIONS))
        sizes = list(METER_SIZES) + sorted(
            {x.size for x in self.records.tariffs} - set(METER_SIZES))
        fields = [
            self.combo(form, "Service area", SERVICE_AREAS, t.area if t else MAIN_AREA)[0],
            self.combo(form, "Classification", classes, t.classification if t else classes[0])[0],
            self.combo(form, "Meter size", sizes, t.size if t else sizes[0])[0],
            self.entry(form, "First month (YYYY-MM)", t.start if t else "")[0],
            self.entry(form, "Last month (YYYY-MM, blank = ongoing)",
                       "" if not t or t.end == ONGOING else t.end)[0],
            self.entry(form, "Minimum charge (PHP)", str(t.minimum) if t else "")[0],
            self.entry(form, "Included volume (m³)", str(t.included) if t else "")[0],
            self.entry(form, "Brackets (upper=PHP per m³, end with *=rate)", describe(t) if t else "")[0],
            self.entry(form, "Source and effective date", t.source if t else "")[0],
        ]

        def save():
            area, klass, size, start, end, minimum, included, brackets, source = [
                v.get().strip() for v in fields]
            required(klass, "a classification")
            for old in self.records.tariffs:
                if old.classification.casefold() == klass.casefold():
                    klass = old.classification
                    break
            required(size, "a meter size")
            required(source, "a source and effective date")
            end = month(end) if end else ONGOING
            if month(start) > end:
                raise ValueError("The last month must be on or after the first.")
            volume = number(included)
            tariff = Tariff(klass, size, start, end, number(minimum), volume,
                            parse_brackets(brackets, volume), source, area)
            self.records.save_tariff(tariff, existing)
            top.destroy()
            self.persist()
            self.refresh()
            return "Tariff updated. Saved bills keep their original rates." if existing else "Tariff added."
        bar = ttk.Frame(form, style="Card.TFrame")
        bar.pack(fill="x", pady=(14, 0))
        ttk.Button(bar, text="Cancel", command=top.destroy).pack(side="left")
        ttk.Button(bar, text="Save", style="Accent.TButton", command=lambda: self.run(save)).pack(side="right")

    # ---- readings & billing
    def build_readings(self, page):
        self.header(page, "Readings & Billing")
        body = ttk.Frame(page, style="Page.TFrame")
        body.pack(fill="both", expand=True)
        form = ttk.Frame(body, style="Card.TFrame", padding=16)
        form.pack(side="left", fill="y", padx=(0, 16))
        self.label(form, "Meter readings", style="H2.TLabel").pack(anchor="w")
        self.r_account, self.r_account_box = self.combo(form, "Account ID", [])
        self.r_account_box.bind("<<ComboboxSelected>>", self.fill_previous_reading)
        self.label(form, "Billing month").pack(anchor="w", pady=(8, 2))
        self.r_month = MonthPicker(form)
        self.r_month.set(date.today().strftime("%Y-%m"))
        self.r_prev, _ = self.entry(form, "Previous reading (m³)")
        self.r_month.month.trace_add("write", self.fill_previous_reading)
        self.r_month.year.trace_add("write", self.fill_previous_reading)
        self.r_curr, _ = self.entry(form, "Current reading (m³)")
        row = ttk.Frame(form, style="Card.TFrame")
        row.pack(fill="x", pady=12)
        ttk.Button(row, text="Compute preview", command=lambda: self.run(self.preview_bill)).pack(side="left")
        ttk.Button(row, text="Clear", command=self.clear_readings).pack(side="left", padx=8)
        ttk.Button(form, text="Save bill", style="Accent.TButton",
                   command=lambda: self.run(self.save_bill)).pack(fill="x")
        self.result = ttk.Frame(body, style="Card.TFrame", padding=16)
        self.result.pack(side="left", fill="both", expand=True)
        self.label(self.result, "Choose an account, enter readings, then Compute preview.",
                   foreground=MUTED).pack(anchor="w")

    def fill_previous_reading(self, *_):
        """Update the suggested reading when the account, month, or year changes."""
        account = self.account_of(self.r_account.get())
        try:
            period = self.r_month.value()
        except ValueError:
            period = ""
        if not account or not period:
            self.r_prev.set("")
            return
        last = self.records.last_reading(account, before_period=period)
        self.r_prev.set("" if last is None else f"{last:.2f}")
        latest = max((bill.period for bill in self.records.bills if bill.account == account), default="")
        if latest and period <= latest:
            self.status.set(f"The latest bill for this account is {period_label(latest)}. Bill a later month.")
        elif last is None:
            self.status.set("No earlier bill for this account. Enter the previous reading manually.")
        else:
            self.status.set(f"Previous reading filled in from the latest earlier bill ({last:.2f} m³).")

    def clear_readings(self):
        for var in (self.r_account, self.r_month, self.r_prev, self.r_curr):
            var.set("")
        for child in self.result.winfo_children():
            child.destroy()
        self.status.set("Form cleared.")

    def read_form(self):
        account = self.account_of(self.r_account.get())
        required(account, "an account (choose one from the list)")
        period = required(self.r_month.value(), "a billing month")
        return (self.records.customer(account), period,
                number(self.r_prev.get()), number(self.r_curr.get()))

    def preview_bill(self):
        customer, period, previous, current = self.read_form()
        bill = self.records.build_bill(customer, period, previous, current)
        self.render_bill(self.result, bill, unsaved=True)
        return f"Preview total: {peso(bill.total)}."

    def save_bill(self):
        customer, period, previous, current = self.read_form()
        bill = self.records.issue(customer, period, previous, current)
        self.persist()
        self.render_bill(self.result, bill)
        self.refresh()
        return f"{bill.bill_id} saved for {peso(bill.total)}."

    def render_bill(self, holder, bill, unsaved=False):
        """Shared bill view used by Readings & Billing and Payments & History."""
        for child in holder.winfo_children():
            child.destroy()
        top = ttk.Frame(holder, style="Card.TFrame")
        top.pack(fill="x")
        names = ttk.Frame(top, style="Card.TFrame")
        names.pack(side="left")
        self.label(names, "Unsaved calculation" if unsaved else f"{bill.bill_id} · {bill.period}",
                   foreground=MUTED).pack(anchor="w")
        self.label(names, bill.name, font=(FONT, 20, "bold")).pack(anchor="w")
        self.label(names, f"{bill.account} · {bill.classification} · {bill.area}",
                   foreground=MUTED).pack(anchor="w")
        if not unsaved:
            status = bill.status()
            self.label(top, f"  {status}  ", CARD2, foreground=PILL[status], font=(FONT, 10, "bold")).pack(side="right", anchor="n")

        stats = ttk.Frame(holder, style="Card2.TFrame", padding=12)
        stats.pack(fill="x", pady=12)
        for col, (title, big, small) in enumerate([
                ("Consumption", f"{bill.usage:.2f} m³", bill.period),
                ("Meter readings", f"{bill.previous:.2f} → {bill.current:.2f}", "Cubic meters"),
                ("Meter", bill.meter_id, bill.size)]):
            self.label(stats, title, CARD2, foreground=MUTED).grid(row=0, column=col, sticky="w")
            self.label(stats, big, CARD2, foreground=ACCENT if col == 0 else TEXT,
                       font=(FONT, 14, "bold")).grid(row=1, column=col, sticky="w")
            self.label(stats, small, CARD2, foreground=MUTED).grid(row=2, column=col, sticky="w")
            stats.columnconfigure(col, weight=1)

        lower = ttk.Frame(holder, style="Card.TFrame")
        lower.pack(fill="x")
        charges = ttk.Frame(lower, style="Card2.TFrame", padding=12)
        charges.pack(side="left", fill="both", expand=True)
        self.label(charges, "Itemized charges", CARD2, style="H2.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        for index, (text, amount) in enumerate(bill.charges, start=1):
            self.label(charges, text, CARD2).grid(row=index, column=0, sticky="w", pady=3)
            self.label(charges, peso(amount), CARD2, font=(FONT, 10, "bold")).grid(row=index, column=1, sticky="e", pady=3)
        charges.columnconfigure(0, weight=1)

        earlier = self.records.earlier_balance(bill)
        credit = bill.paid_by("Credit")
        if unsaved:        # a saved bill picks up the customer's credit automatically
            credit = min(self.records.customer(bill.account).credit, bill.total)
        here = bill.balance() - (credit if unsaved else ZERO)
        totals = ttk.Frame(lower, style="Card2.TFrame", padding=12)
        totals.pack(side="left", fill="y", padx=(12, 0))
        self.label(totals, "Total due through this month", CARD2, foreground=MUTED).grid(row=0, column=0, columnspan=2, sticky="w")
        self.label(totals, peso(earlier + here), CARD2, foreground=ACCENT,
                   font=(FONT, 20, "bold")).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))
        for index, (text, amount) in enumerate([("Current bill", bill.total),
                                                ("Credit applied", credit),
                                                ("Payments received", bill.paid_by("Cash")),
                                                ("This bill's balance", here),
                                                ("Balance forward (earlier bills)", earlier)], start=2):
            self.label(totals, text, CARD2).grid(row=index, column=0, sticky="w", pady=2, padx=(0, 24))
            self.label(totals, peso(amount), CARD2, font=(FONT, 10, "bold")).grid(row=index, column=1, sticky="e")

        notes = f"Tariff source · {source_name(bill.source)}\nOriginal bracket rates · {bill.rate_description}"
        for payment in bill.payments:
            notes += f"\n{payment.source} applied · {peso(payment.applied)}"
        held = self.records.customer(bill.account).credit
        if held > ZERO:
            notes += f"\nAccount credit available for future bills · {peso(held)}"
        self.label(holder, notes, foreground=MUTED, justify="left").pack(anchor="w", pady=10)

    # ---- payments & history
    def build_history(self, page):
        self.header(page, "Payments & History")
        body = ttk.Frame(page, style="Page.TFrame")
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, style="Card.TFrame", padding=16)
        left.pack(side="left", fill="y", padx=(0, 16))
        self.label(left, "Bill history", style="H2.TLabel").pack(anchor="w")
        self.h_account, self.h_account_box = self.combo(left, "Account ID", ["All customers"], "All customers")
        self.h_month, self.h_month_box = self.combo(left, "Billing month", ["All months"], "All months")
        ttk.Button(left, text="Apply filters", command=self.refresh_history).pack(anchor="w", pady=10)
        self.history = self.table(left, ["Bill", "Account", "Month", "Status"], height=14)
        for column in ("Bill", "Account", "Month", "Status"):
            self.history.column(column, width=72)
        self.history.bind("<<TreeviewSelect>>", self.history_selected)

        right = ttk.Frame(body, style="Page.TFrame")
        right.pack(side="left", fill="both", expand=True)
        bar = ttk.Frame(right, style="Card.TFrame", padding=12)
        bar.pack(fill="x", pady=(0, 12))
        self.pay_label = self.label(bar, "Select a bill.")
        self.pay_label.pack(side="left")
        self.btn_pay = ttk.Button(bar, text="Record payment", style="Accent.TButton", state="disabled",
                                  command=lambda: self.run(self.payment_dialog))
        self.btn_pay.pack(side="right")
        self.detail = ttk.Frame(right, style="Card.TFrame", padding=16)
        self.detail.pack(fill="both", expand=True)

    def chosen_bill(self):
        bill_id = self.selected(self.history, "a bill")
        for bill in self.records.bills:
            if bill.bill_id == bill_id:
                return bill
        raise ValueError("The selected bill could not be found.")

    def refresh_history(self):
        account = self.account_of(self.h_account.get())
        period = parse_label(self.h_month.get())
        rows = []
        for bill in self.records.bills:
            if account and bill.account != account:
                continue
            if period and bill.period != period:
                continue
            rows.append((bill.bill_id, (bill.bill_id, bill.account, bill.period, bill.status())))
        self.rows(self.history, rows)
        self.history_selected()

    def history_selected(self, event=None):
        if self.history.selection():
            bill = self.chosen_bill()
            self.render_bill(self.detail, bill)
            due = self.records.earlier_balance(bill) + bill.balance()
            self.pay_label.configure(text=f"{bill.bill_id} · {peso(due)} due through this bill")
            self.btn_pay.configure(state="normal")
        else:
            for child in self.detail.winfo_children():
                child.destroy()
            self.pay_label.configure(text="Select a bill.")
            self.btn_pay.configure(state="disabled")

    def payment_dialog(self):
        bill = self.chosen_bill()
        customer = self.records.customer(bill.account)
        due = self.records.earlier_balance(bill) + bill.balance()
        top, body = self.modal("Record payment")
        self.label(body, "Record payment", style="H2.TLabel").pack(anchor="w")
        self.label(body, f"{bill.name} · {bill.bill_id} · {bill.period}", foreground=MUTED).pack(anchor="w")
        self.label(body, f"Total due through this bill  {peso(due)}", font=(FONT, 14, "bold"),
                   foreground=ACCENT).pack(anchor="w", pady=8)
        self.label(body, "Payments go to the oldest unpaid bill first.\n"
                         "Anything extra is kept as credit for future bills.",
                   foreground=MUTED, justify="left").pack(anchor="w")
        cash, _ = self.entry(body, "Cash received (PHP)", str(due) if due > ZERO else "")
        applied, kept, remaining = (tk.StringVar(value=peso(ZERO)) for _ in range(3))
        sums = ttk.Frame(body, style="Card2.TFrame", padding=10)
        sums.pack(fill="x", pady=10)
        for index, (text, var) in enumerate([("Applied to unpaid bills", applied),
                                             ("Kept as credit", kept),
                                             ("Still unpaid on this account", remaining)]):
            self.label(sums, text, CARD2).grid(row=index, column=0, sticky="w", pady=2)
            self.label(sums, "", CARD2, textvariable=var, font=(FONT, 10, "bold")).grid(row=index, column=1, sticky="e")
            sums.columnconfigure(0, weight=1)

        def update(*_):
            try:
                received = number(cash.get())
            except ValueError:
                return                                   # ignore half-typed input
            plan, extra = self.records.plan_payment(customer.account, received)
            used = sum((amount for _, amount in plan), ZERO)
            applied.set(peso(used))
            kept.set(peso(extra))
            remaining.set(peso(self.records.outstanding(customer.account) - used))
        cash.trace_add("write", update)
        update()

        def confirm():
            receipt = self.records.receive_payment(customer, number(cash.get()))   # rejects zero
            top.destroy()
            self.persist()
            self.refresh()
            message = f"Applied {peso(receipt.applied)} to {len(receipt.allocations)} bill(s)."
            if receipt.kept > ZERO:
                message += f" {peso(receipt.kept)} kept as credit."
            return message
        bar = ttk.Frame(body, style="Card.TFrame")
        bar.pack(fill="x", pady=(6, 0))
        ttk.Button(bar, text="Cancel", command=top.destroy).pack(side="left")
        ttk.Button(bar, text="Confirm payment", style="Accent.TButton",
                   command=lambda: self.run(confirm)).pack(side="right")

    # ---- reports
    def build_reports(self, page):
        self.header(page, "Reports")
        box = self.card(page, fill="both", expand=True)
        bar = ttk.Frame(box, style="Card.TFrame")
        bar.pack(fill="x")
        self.rep_month, self.rep_month_box = self.combo(bar, "Billing month", ["All months"], "All months")
        self.rep_area, _ = self.combo(bar, "Service area", ["All areas", *SERVICE_AREAS], "All areas")
        row = ttk.Frame(box, style="Card.TFrame")
        row.pack(fill="x", pady=10)
        ttk.Button(row, text="Apply filters", command=self.refresh_reports).pack(side="left")
        ttk.Button(row, text="Export CSV", style="Accent.TButton",
                   command=lambda: self.run(self.export)).pack(side="left", padx=8)
        self.label(box, "All-month customer counts show active accounts. Monthly counts show billed accounts.",
                   foreground=MUTED).pack(anchor="w")
        self.report_columns = ["Classification", "Customers", "Usage (m³)", "Billed (PHP)",
                               "Collected (PHP)", "Balance (PHP)"]
        self.report = self.table(box, self.report_columns)

    def report_period(self):
        return parse_label(self.rep_month.get())

    def report_area(self):
        return self.rep_area.get() if self.rep_area.get() in SERVICE_AREAS else ""

    def report_rows(self):
        rows = []
        for classification, row in sorted(self.records.summary(self.report_period(),
                                                               self.report_area()).items()):
            accounts, usage, billed, collected, balance = row
            rows.append((classification, len(accounts), f"{usage:.2f}", f"{billed:.2f}",
                         f"{collected:.2f}", f"{balance:.2f}"))
        return rows

    def refresh_reports(self):
        self.rows(self.report, [(str(i), row) for i, row in enumerate(self.report_rows())])

    def export(self):
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return None
        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Billing month", "Service area"] + self.report_columns)
            for row in self.report_rows():
                writer.writerow([self.report_period() or "All months",
                                 self.report_area() or "All areas", *row])
        return "Report exported."

    # ---- single refresh point
    def refresh(self):
        records = self.records
        billed = sum((b.total for b in records.bills), ZERO)
        collected = sum((b.collected() for b in records.bills), ZERO)
        self.stats["Active customers"].set(str(sum(c.active for c in records.customers)))
        self.stats["Water billed"].set(f"{sum((b.usage for b in records.bills), ZERO):.2f} m³")
        self.stats["Total billed"].set(peso(billed))
        self.stats["Collections"].set(peso(collected))
        self.stats["Outstanding"].set(peso(billed - collected))
        self.stats["Credit held"].set(peso(sum((c.credit for c in records.customers), ZERO)))
        months = ["All months", *[period_label(p) for p in sorted({b.period for b in records.bills})]]
        self.h_month_box["values"] = months
        self.rep_month_box["values"] = months
        self.r_month.set_years(self.year_choices())
        names = [f"{c.name} · {c.account}" for c in records.customers if c.active]
        self.r_account_box["values"] = names
        self.h_account_box["values"] = ["All customers", *[f"{c.name} · {c.account}" for c in records.customers]]
        self.refresh_customers()
        self.rows(self.tariff_table, [
            (str(i), (t.area, t.classification, t.size, t.start, "Ongoing" if t.end == ONGOING else t.end,
                      peso(t.minimum),
                      source_name(t.source)))
            for i, t in enumerate(records.tariffs)])
        self.tariff_selected()
        self.refresh_history()
        self.refresh_reports()


