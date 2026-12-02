"""COWD Water Billing: run this file with Python 3.10+ (needs Tkinter)."""

import tkinter as tk
from decimal import Decimal
from tkinter import messagebox

import rates
import storage
from billing import Customer, Meter, Records, peso


def load_records(window):
    """Open the JSON save file. Returns None when there is no usable file."""
    try:
        return storage.load()
    except ValueError as error:
        kept = storage.set_aside()          # keep the bad file so the next save cannot overwrite it
        messagebox.showwarning("Save file not loaded",
                               f"{error}\n\nStarting with empty records."
                               + (f"\nThe old file was kept as {kept}." if kept else ""), parent=window)
    except OSError as error:
        messagebox.showwarning("Save file not loaded",
                               f"Could not read the save file:\n{error}\n\nStarting with empty records.",
                               parent=window)
    return None


def persist(records, window):
    try:
        storage.save(records)
    except OSError as error:
        messagebox.showerror("Could not save data",
                             f"Your changes are in memory but not on disk:\n{error}", parent=window)


if __name__ == "__main__":
    window = tk.Tk()
    window.title("COWD Water Billing")
    window.geometry("800x500")
    records = load_records(window)
    if records is not None:
        note = f"Loaded from {storage.SAVE_PATH}"
    else:                                    # first run: built-in rates plus one sample account
        records = Records()
        rates.seed_tariffs(records)
        sample = Customer("SAMPLE-1", "Sample Customer", "Residential", "N/A")
        sample.meter = Meter("SAMPLE-M1", "1/2 inch")
        records.customers.append(sample)
        records.issue(sample, "2026-11", Decimal("100"), Decimal("145"))
        records.receive_payment(sample, Decimal("1000.00"))
        persist(records, window)
        note = f"First run: sample data saved to {storage.SAVE_PATH}"
    lines = [note, "",
             f"{len(records.tariffs)} tariffs · {len(records.customers)} customers · {len(records.bills)} bills", ""]
    for bill in records.bills:
        lines.append(f"{bill.bill_id} {bill.name} {bill.period}: {peso(bill.total)}, "
                     f"balance {peso(bill.balance())} ({bill.status()})")
    lines += ["", "Close this window and run it again to see the saved data load.",
              "The screens are added in a later step."]
    tk.Label(window, text="\n".join(lines), justify="center").pack(expand=True)
    window.mainloop()
