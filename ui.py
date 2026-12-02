"""
COWD Water Billing screens (Tkinter). The window, the sidebar navigation and the
Customers & Meters, Tariffs, Readings & Billing and Payments & History screens.
Default widgets only, no styling yet.
"""

import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

import storage
from billing import (MAIN_AREA, ONGOING, SERVICE_AREAS, ZERO, Customer, Meter, Records, Tariff, describe,
                     month, number, parse_brackets, peso, required)
from rates import seed_tariffs, source_name

PAGES = ["Dashboard", "Customers & Meters", "Tariffs",
         "Readings & Billing", "Payments & History", "Reports"]


class App:
    def __init__(self, root):
        self.root = root
        root.title("COWD Water Billing")
        root.geometry("1000x650")
        self.records = self.load_records()

        side = ttk.Frame(root)                       # left: one button per page
        side.pack(side="left", fill="y", padx=8, pady=8)
        self.main = ttk.Frame(root)                  # right: the page that is showing
        self.main.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        self.status = tk.StringVar(value="Ready.")
        ttk.Label(self.main, textvariable=self.status).pack(side="bottom", anchor="w")

        self.pages, self.nav = {}, {}
        for name in PAGES:
            self.nav[name] = ttk.Button(side, text=name, command=lambda n=name: self.show(n))
            self.nav[name].pack(fill="x", pady=2)
            self.pages[name] = ttk.Frame(self.main)

        self.build_dashboard(self.pages["Dashboard"])
        self.build_customers(self.pages["Customers & Meters"])
        self.build_tariffs(self.pages["Tariffs"])
        self.build_readings(self.pages["Readings & Billing"])
        self.build_history(self.pages["Payments & History"])
        self.build_reports(self.pages["Reports"])
        self.show("Dashboard")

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
        """Save everything. Screens call this after every change (used from the next step on)."""
        try:
            storage.save(self.records, storage.SAVE_PATH)
        except OSError as error:
            messagebox.showerror("Could not save data",
                                 f"Your changes are in memory but not on disk:\n{error}",
                                 parent=self.root)

    # ---- navigation
    def show(self, name):
        for page in self.pages.values():
            page.pack_forget()
        self.pages[name].pack(fill="both", expand=True)
        for page_name, button in self.nav.items():
            button.state(["disabled"] if page_name == name else ["!disabled"])   # the open page's button
        self.refresh()
        self.status.set(name)

    def header(self, page, title):
        ttk.Label(page, text=title).pack(anchor="w", pady=(0, 8))

    def run(self, action):
        """Run a button's action. A ValueError message is shown instead of crashing."""
        try:
            message = action()
        except (ValueError, OSError) as error:
            messagebox.showerror("Check this action", str(error), parent=self.root)
        else:
            if message:
                self.status.set(message)

    # ---- small helpers the screens share
    def entry(self, parent, label, initial=""):
        """A label with a text box. Returns (variable, widget)."""
        ttk.Label(parent, text=label).pack(anchor="w")
        var = tk.StringVar(value=initial)
        widget = ttk.Entry(parent, textvariable=var, width=34)
        widget.pack(fill="x")
        return var, widget

    def combo(self, parent, label, values, initial=""):
        """A label with a drop-down list. Returns (variable, widget)."""
        ttk.Label(parent, text=label).pack(anchor="w")
        var = tk.StringVar(value=initial)
        widget = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=32)
        widget.pack(fill="x")
        return var, widget

    def modal(self, title):
        """A pop-up window that must be closed before going back to the main one."""
        top = tk.Toplevel(self.root)
        top.title(title)
        top.transient(self.root)
        body = ttk.Frame(top, padding=12)
        body.pack()
        top.wait_visibility()
        top.grab_set()
        return top, body

    def dialog_buttons(self, top, body, save):
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(12, 0))
        ttk.Button(bar, text="Cancel", command=top.destroy).pack(side="left")
        ttk.Button(bar, text="Save", command=lambda: self.run(save)).pack(side="right")

    def table(self, parent, columns, height=12):
        frame = ttk.Frame(parent)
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
        """Replace a table's rows. rows = [(row id, values)]. The selected row stays selected."""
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
        """Drop-down text is 'Name · ACCOUNT'; 'All customers' or blank means no filter."""
        if not label or label == "All customers":
            return ""
        return label.split("·")[-1].strip().upper()

    # ---- pages
    def build_dashboard(self, page):
        self.header(page, "Dashboard")
        self.totals = tk.StringVar()
        ttk.Label(page, textvariable=self.totals, justify="left").pack(anchor="w")

    def build_customers(self, page):
        self.header(page, "Customers & Meters")
        ttk.Button(page, text="Add customer", command=lambda: self.run(self.customer_dialog)).pack(anchor="w")
        bar = ttk.Frame(page)
        bar.pack(fill="x", pady=4)
        self.search = tk.StringVar()
        ttk.Label(bar, text="Name or account ID").pack(side="left")
        ttk.Entry(bar, textvariable=self.search).pack(side="left", padx=4)
        ttk.Button(bar, text="Search", command=self.refresh_customers).pack(side="left")
        self.customer_table = self.table(page, ["Account", "Name", "Classification", "Service area",
                                                "Business type", "Meter", "Size", "Status"])
        self.customer_table.column("Service area", width=140)
        foot = ttk.Frame(page)
        foot.pack(fill="x")
        self.hint = ttk.Label(foot, text="Select a customer to manage their account.")
        self.hint.pack(side="left")
        self.btn_deactivate = ttk.Button(foot, text="Remove / deactivate", state="disabled",
                                         command=lambda: self.run(self.deactivate))
        self.btn_deactivate.pack(side="right")
        self.btn_edit = ttk.Button(foot, text="Edit customer", state="disabled",
                                   command=lambda: self.run(lambda: self.customer_dialog(self.chosen_customer())))
        self.btn_edit.pack(side="right")
        self.customer_table.bind("<<TreeviewSelect>>", self.customer_selected)

    def chosen_customer(self):
        return self.records.customer(self.selected(self.customer_table, "a customer"))

    def customer_selected(self, event=None):
        selection = self.customer_table.selection()
        state = "normal" if selection else "disabled"
        self.btn_edit.configure(state=state)
        self.btn_deactivate.configure(state=state)
        if selection:
            customer = self.records.customer(selection[0])
            self.hint.configure(text=f"Selected: {customer.account} - {customer.name}")
        else:
            self.hint.configure(text="Select a customer to manage their account.")

    def customer_details(self, account, name, classification, area, business, meter_id, size, existing=None):
        """Check the form values. Returns (account, name, classification, area, business, meter)."""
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
        self.dialog_buttons(top, form, save)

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

    def build_tariffs(self, page):
        self.header(page, "Tariffs")
        ttk.Button(page, text="Add tariff", command=lambda: self.run(self.tariff_dialog)).pack(anchor="w")
        self.tariff_table = self.table(page, ["Service area", "Classification", "Meter size", "From",
                                              "Through", "Minimum", "Source"])
        self.tariff_table.column("Service area", width=140)
        self.tariff_table.column("Source", width=240)
        self.tariff_table.bind("<<TreeviewSelect>>", self.tariff_selected)
        foot = ttk.Frame(page)
        foot.pack(fill="x")
        self.tariff_hint = ttk.Label(foot, text="Select a rate schedule to see its brackets.")
        self.tariff_hint.pack(side="left")
        self.btn_tariff = ttk.Button(foot, text="Edit tariff", state="disabled",
                                     command=lambda: self.run(lambda: self.tariff_dialog(self.chosen_tariff())))
        self.btn_tariff.pack(side="right")

    def chosen_tariff(self):
        return self.records.tariffs[int(self.selected(self.tariff_table, "a rate schedule"))]

    def tariff_selected(self, event=None):
        selection = self.tariff_table.selection()
        self.btn_tariff.configure(state="normal" if selection else "disabled")
        if selection:
            t = self.records.tariffs[int(selection[0])]
            self.tariff_hint.configure(
                text=f"{t.area} - {t.classification} - {t.size}: minimum {peso(t.minimum)} covers "
                     f"{t.included:f} m3. Brackets: {describe(t)}")
        else:
            self.tariff_hint.configure(text="Select a rate schedule to see its brackets.")

    def tariff_dialog(self, existing=None):
        top, form = self.modal("Edit tariff" if existing else "Add tariff")
        t = existing
        fields = [
            self.combo(form, "Service area", SERVICE_AREAS, t.area if t else MAIN_AREA)[0],
            self.entry(form, "Classification", t.classification if t else "")[0],
            self.entry(form, "Meter size", t.size if t else "")[0],
            self.entry(form, "First month (YYYY-MM)", t.start if t else "")[0],
            self.entry(form, "Last month (YYYY-MM, blank = ongoing)",
                       "" if not t or t.end == ONGOING else t.end)[0],
            self.entry(form, "Minimum charge (PHP)", str(t.minimum) if t else "")[0],
            self.entry(form, "Included volume (m3)", str(t.included) if t else "")[0],
            self.entry(form, "Brackets (upper=PHP per m3, end with *=rate)", describe(t) if t else "")[0],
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
        self.dialog_buttons(top, form, save)

    def refresh_tariffs(self):
        self.rows(self.tariff_table, [
            (str(i), (t.area, t.classification, t.size, t.start,
                      "Ongoing" if t.end == ONGOING else t.end, peso(t.minimum), t.source))
            for i, t in enumerate(self.records.tariffs)])
        self.tariff_selected()

    # ---- readings & billing
    def build_readings(self, page):
        self.header(page, "Readings & Billing")
        form = ttk.LabelFrame(page, text="Meter readings", padding=8)
        form.pack(side="left", fill="y", padx=(0, 8))
        self.r_account, self.r_account_box = self.combo(form, "Account ID", [])
        self.r_account_box.bind("<<ComboboxSelected>>", self.account_chosen)
        self.r_month, _ = self.entry(form, "Billing month (YYYY-MM)", date.today().strftime("%Y-%m"))
        self.r_prev, _ = self.entry(form, "Previous reading (m³)")
        self.r_curr, _ = self.entry(form, "Current reading (m³)")
        self.r_alert, _ = self.entry(form, "Alert threshold (m³, optional)")
        row = ttk.Frame(form)
        row.pack(fill="x", pady=8)
        ttk.Button(row, text="Compute preview", command=lambda: self.run(self.preview_bill)).pack(side="left")
        ttk.Button(row, text="Clear", command=self.clear_readings).pack(side="left", padx=4)
        ttk.Button(form, text="Save bill", command=lambda: self.run(self.save_bill)).pack(fill="x")
        self.result = ttk.Frame(page)
        self.result.pack(side="left", fill="both", expand=True)
        ttk.Label(self.result, text="Choose an account, enter readings, then Compute preview.").pack(anchor="w")

    def account_chosen(self, event=None):
        """Fill in the previous reading from the customer's most recent saved bill."""
        last = self.records.last_reading(self.account_of(self.r_account.get()))
        if last is None:
            self.r_prev.set("")
        else:
            self.r_prev.set(f"{last:.2f}")
            self.status.set(f"Previous reading filled in from the last saved bill ({last:.2f} m³).")

    def clear_readings(self):
        for var in (self.r_account, self.r_month, self.r_prev, self.r_curr, self.r_alert):
            var.set("")
        for child in self.result.winfo_children():
            child.destroy()
        self.status.set("Form cleared.")

    def read_form(self):
        account = self.account_of(self.r_account.get())
        required(account, "an account (choose one from the list)")
        period = month(required(self.r_month.get().strip(), "a billing month"))
        return (self.records.customer(account), period,
                number(self.r_prev.get()), number(self.r_curr.get()))

    def alert_text(self, bill):
        """Optional warning when usage is above the threshold typed on the form."""
        text = self.r_alert.get().strip()
        if text and bill.usage > number(text):
            return f" High consumption: {bill.usage:f} m³ exceeds {number(text):f} m³."
        return ""

    def preview_bill(self):
        customer, period, previous, current = self.read_form()
        bill = self.records.build_bill(customer, period, previous, current)
        self.render_bill(self.result, bill, unsaved=True)
        return f"Preview total: {peso(bill.total)}." + self.alert_text(bill)

    def save_bill(self):
        customer, period, previous, current = self.read_form()
        bill = self.records.issue(customer, period, previous, current)
        self.persist()
        self.render_bill(self.result, bill)
        self.refresh()
        return f"{bill.bill_id} saved for {peso(bill.total)}." + self.alert_text(bill)

    def render_bill(self, holder, bill, unsaved=False):
        """Shared bill view used by Readings & Billing and Payments & History."""
        for child in holder.winfo_children():
            child.destroy()
        title = "Unsaved calculation" if unsaved else f"{bill.bill_id} · {bill.period} · {bill.status()}"
        ttk.Label(holder, text=title).pack(anchor="w")
        ttk.Label(holder, text=bill.name).pack(anchor="w")
        ttk.Label(holder, text=f"{bill.account} · {bill.classification} · {bill.area}").pack(anchor="w")
        ttk.Label(holder, text=f"Consumption {bill.usage:.2f} m³ · readings {bill.previous:.2f} → "
                               f"{bill.current:.2f} · meter {bill.meter_id} ({bill.size})").pack(anchor="w", pady=6)

        charges = ttk.LabelFrame(holder, text="Itemized charges", padding=8)
        charges.pack(fill="x")
        for index, (text, amount) in enumerate(bill.charges):
            ttk.Label(charges, text=text).grid(row=index, column=0, sticky="w", pady=2)
            ttk.Label(charges, text=peso(amount)).grid(row=index, column=1, sticky="e", padx=(24, 0))
        charges.columnconfigure(0, weight=1)

        earlier = self.records.earlier_balance(bill)
        credit = bill.paid_by("Credit")
        if unsaved:        # a saved bill picks up the customer's credit automatically
            credit = min(self.records.customer(bill.account).credit, bill.total)
        here = bill.balance() - (credit if unsaved else ZERO)
        totals = ttk.LabelFrame(holder, text="Total due through this month", padding=8)
        totals.pack(fill="x", pady=8)
        for index, (text, amount) in enumerate([("Current bill", bill.total),
                                                ("Credit applied", credit),
                                                ("Payments received", bill.paid_by("Cash")),
                                                ("This bill's balance", here),
                                                ("Balance forward (earlier bills)", earlier),
                                                ("Total due", earlier + here)]):
            ttk.Label(totals, text=text).grid(row=index, column=0, sticky="w", pady=1)
            ttk.Label(totals, text=peso(amount)).grid(row=index, column=1, sticky="e", padx=(24, 0))
        totals.columnconfigure(0, weight=1)

        notes = f"Tariff source: {source_name(bill.source)}\nOriginal bracket rates: {bill.rate_description}"
        for payment in bill.payments:
            notes += f"\n{payment.source} applied: {peso(payment.applied)}"
        held = self.records.customer(bill.account).credit
        if held > ZERO:
            notes += f"\nAccount credit available for future bills: {peso(held)}"
        ttk.Label(holder, text=notes, justify="left").pack(anchor="w")

    # ---- payments & history
    def build_history(self, page):
        self.header(page, "Payments & History")
        left = ttk.LabelFrame(page, text="Bill history", padding=8)
        left.pack(side="left", fill="y", padx=(0, 8))
        self.h_account, self.h_account_box = self.combo(left, "Account ID", ["All customers"], "All customers")
        self.h_month, self.h_month_box = self.combo(left, "Billing month", ["All months"], "All months")
        ttk.Button(left, text="Apply filters", command=self.refresh_history).pack(anchor="w", pady=6)
        self.history = self.table(left, ["Bill", "Account", "Month", "Status"], height=14)
        for column in ("Bill", "Account", "Month", "Status"):
            self.history.column(column, width=72)
        self.history.bind("<<TreeviewSelect>>", self.history_selected)

        right = ttk.Frame(page)
        right.pack(side="left", fill="both", expand=True)
        bar = ttk.Frame(right)
        bar.pack(fill="x", pady=(0, 8))
        self.pay_label = ttk.Label(bar, text="Select a bill.")
        self.pay_label.pack(side="left")
        self.btn_pay = ttk.Button(bar, text="Record payment", state="disabled",
                                  command=lambda: self.run(self.payment_dialog))
        self.btn_pay.pack(side="right")
        self.detail = ttk.Frame(right)
        self.detail.pack(fill="both", expand=True)

    def chosen_bill(self):
        bill_id = self.selected(self.history, "a bill")
        for bill in self.records.bills:
            if bill.bill_id == bill_id:
                return bill
        raise ValueError("The selected bill could not be found.")

    def refresh_history(self):
        account = self.account_of(self.h_account.get())
        period = "" if self.h_month.get() == "All months" else self.h_month.get()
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
        ttk.Label(body, text=f"{bill.name} · {bill.bill_id} · {bill.period}").pack(anchor="w")
        ttk.Label(body, text=f"Total due through this bill: {peso(due)}").pack(anchor="w", pady=6)
        ttk.Label(body, text="Payments go to the oldest unpaid bill first.\n"
                             "Anything extra is kept as credit for future bills.", justify="left").pack(anchor="w")
        cash, _ = self.entry(body, "Cash received (PHP)", str(due) if due > ZERO else "")
        applied, kept, remaining = (tk.StringVar(value=peso(ZERO)) for _ in range(3))
        sums = ttk.Frame(body)
        sums.pack(fill="x", pady=8)
        for index, (text, var) in enumerate([("Applied to unpaid bills", applied),
                                             ("Kept as credit", kept),
                                             ("Still unpaid on this account", remaining)]):
            ttk.Label(sums, text=text).grid(row=index, column=0, sticky="w")
            ttk.Label(sums, textvariable=var).grid(row=index, column=1, sticky="e", padx=(24, 0))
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
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(8, 0))
        ttk.Button(bar, text="Cancel", command=top.destroy).pack(side="left")
        ttk.Button(bar, text="Confirm payment", command=lambda: self.run(confirm)).pack(side="right")

    def build_reports(self, page):
        self.header(page, "Reports")
        ttk.Label(page, text="Coming in a later step.").pack(anchor="w")

    # ---- one place that updates every page after something changes
    def refresh(self):
        records = self.records
        self.totals.set(f"Tariffs: {len(records.tariffs)}\n"
                        f"Customers: {len(records.customers)}\n"
                        f"Bills: {len(records.bills)}")
        months = ["All months", *sorted({b.period for b in records.bills})]
        self.h_month_box["values"] = months
        self.r_account_box["values"] = [f"{c.name} · {c.account}" for c in records.customers if c.active]
        self.h_account_box["values"] = ["All customers", *[f"{c.name} · {c.account}" for c in records.customers]]
        self.refresh_customers()
        self.refresh_tariffs()
        self.refresh_history()
