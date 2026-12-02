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
    records.customers.append(sample)
    bill = records.issue(sample, "2026-11", Decimal("100"), Decimal("145"))        # sample data, not saved to disk
    records.receive_payment(sample, Decimal("1000.00"))
    window = tk.Tk()
    window.title("COWD Water Billing")
    window.geometry("800x500")
    tk.Label(window, text=f"{len(records.tariffs)} tariffs loaded\n\n"
                          f"Sample bill {bill.bill_id}: {bill.usage:f} m³ = {peso(bill.total)}\n"
                          f"After a PHP 1,000.00 payment: balance {peso(bill.balance())} ({bill.status()})\n\n"
                          "The screens are added in a later step.", justify="center").pack(expand=True)
    window.mainloop()
