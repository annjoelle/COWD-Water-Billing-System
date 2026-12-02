"""
COWD Water Billing screens (Tkinter). Step 6: the window, the sidebar navigation and
an empty page for each screen. Default widgets only, no styling yet.
"""

import tkinter as tk
from tkinter import messagebox, ttk

import storage
from billing import Records
from rates import seed_tariffs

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

    # ---- pages (each is filled in by a later step)
    def build_dashboard(self, page):
        self.header(page, "Dashboard")
        self.totals = tk.StringVar()
        ttk.Label(page, textvariable=self.totals, justify="left").pack(anchor="w")

    def build_customers(self, page):
        self.header(page, "Customers & Meters")
        ttk.Label(page, text="Coming in the next step.").pack(anchor="w")

    def build_tariffs(self, page):
        self.header(page, "Tariffs")
        ttk.Label(page, text="Coming in the next step.").pack(anchor="w")

    def build_readings(self, page):
        self.header(page, "Readings & Billing")
        ttk.Label(page, text="Coming in a later step.").pack(anchor="w")

    def build_history(self, page):
        self.header(page, "Payments & History")
        ttk.Label(page, text="Coming in a later step.").pack(anchor="w")

    def build_reports(self, page):
        self.header(page, "Reports")
        ttk.Label(page, text="Coming in a later step.").pack(anchor="w")

    # ---- one place that updates every page after something changes
    def refresh(self):
        records = self.records
        self.totals.set(f"Tariffs: {len(records.tariffs)}\n"
                        f"Customers: {len(records.customers)}\n"
                        f"Bills: {len(records.bills)}")
