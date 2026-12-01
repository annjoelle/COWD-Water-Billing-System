"""COWD Water Billing: run this file with Python 3.10+ (needs Tkinter)."""

import tkinter as tk

import rates
from billing import Records

if __name__ == "__main__":
    records = Records()
    rates.seed_tariffs(records)          # load the built-in rate tables
    window = tk.Tk()
    window.title("COWD Water Billing")
    window.geometry("800x500")
    tk.Label(window, text=f"{len(records.tariffs)} tariffs loaded · {len(records.customers)} customers\n"
                          "The screens are added in a later step.").pack(expand=True)
    window.mainloop()
