"""COWD Water Billing: run this file with Python 3.10+ (needs Tkinter)."""

import tkinter as tk
from decimal import Decimal

import rates
from billing import Customer, Meter, Records, peso

if __name__ == "__main__":
    records = Records()
    rates.seed_tariffs(records)          # load the built-in rate tables
    sample = Customer("SAMPLE-1", "Sample Customer", "Residential", "N/A")
    sample.meter = Meter("SAMPLE-M1", "1/2 inch")
    bill = records.build_bill(sample, "2026-11", Decimal("100"), Decimal("145"))   # preview only, not saved
    window = tk.Tk()
    window.title("COWD Water Billing")
    window.geometry("800x500")
    tk.Label(window, text=f"{len(records.tariffs)} tariffs loaded\n\n"
                          f"Sample bill: {bill.usage:f} m³ Residential, 1/2 inch = {peso(bill.total)}\n\n"
                          "The screens are added in a later step.", justify="center").pack(expand=True)
    window.mainloop()
