"""COWD Water Billing: run this file with Python 3.10+ (needs Tkinter)."""

import tkinter as tk

from ui import App

if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
