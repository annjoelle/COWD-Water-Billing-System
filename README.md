# COWD Water Billing

A desktop app that simulates water billing for the Cagayan de Oro Water District (COWD). It is a **CS112 academic project**, not an official billing system, so use fictional data only.

It uses only the Python standard library, so there is nothing to install. Everything you enter is **saved automatically** to a JSON file (`cowd_data.json`) next to the program, so customers, tariffs, bills, payments, and credits are still there the next time you open it.

## What it does

- Keeps a directory of customers, their meters, and the **service area** each one belongs to.
- Computes a bill from meter readings using tiered (bracketed) water rates from that customer's service area.
- Works for any billing month from January 2026 onward, with a month and year picker that grows with the calendar.
- Saves bills, records cash payments, and tracks balances (Unpaid, Partial, Paid).
- Carries money forward: an **overpayment becomes credit** that pays the next bill, and an **underpayment becomes a balance forward** that is due on the next bill.
- Shows summary numbers on a dashboard and exports a report to CSV.

## Requirements

- Python 3.10 or newer with Tkinter (included in the standard Windows installer from python.org)
- Nothing else to install.

## Run it

Keep all the files in the same folder, open a terminal there, and run:

```powershell
python main.py
```

## Project layout

| File | Contents |
|---|---|
| `main.py` | Entry point. Creates the window and starts the app. This is the file you run. |
| `billing.py` | The billing logic, with no Tkinter: input helpers and the `Customer`, `Meter`, `Tariff`, `Billing`, `Payment`, `Receipt` and `Records` classes, including credit and payment allocation. |
| `rates.py` | The built-in rate tables (`RATE_TABLES`) and `seed_tariffs`. Edit this file when new rates are published. |
| `storage.py` | Saves and loads everything as JSON (`cowd_data.json`). |
| `ui.py` | The Tkinter interface: theme, sidebar, the six screens, dialogs, and CSV export. |
| `test_billing.py` | 25 automated tests for the billing logic, rates, and storage. |
| `.gitignore` | Keeps your saved data (`cowd_data.json`, `.bad`, `.tmp`) and `__pycache__` out of Git. |
| `cowd_data.json` | Created the first time you save something. This is your data. |

`billing.py`, `rates.py` and `storage.py` do not import Tkinter, so they can be tested on their own. Run the tests from this folder:

```powershell
python -m unittest -v
```

## Quick start (5 minutes)

1. On the **Dashboard**, click **Load practice example**. This adds four fictional customers, each with a 1/2 inch meter:
   - Sample Resident (Residential, Main Service Area)
   - Sample Office (Government, Main Service Area)
   - Sample Shop (Commercial, Main Service Area)
   - Sample Subdivision Resident (Residential, Outside Service Area Subdivision)

   It also fills in the billing form for "Sample Resident" with readings of 100 → 145 m³ for November 2026.
2. You land on **Readings & Billing**. Click **Compute preview**. The itemized bill for 45 m³ appears, totaling **PHP 1,358.90**. Nothing is saved yet.
3. To see the other service area, choose "Sample Subdivision Resident" in the account list and preview again. The same 45 m³ now costs **PHP 1,448.90**. (Choosing an account fills in the previous reading from that customer's latest bill before the selected month, or clears it if there is none, so re-enter 100 and 145 for this customer.)
4. Click **Save bill**. The bill is posted as `B0001`.
5. Go to **Payments & History**, click the bill in the list, then click **Record payment**.
6. Enter the cash received. The dialog shows how much is applied to unpaid bills, how much is kept as credit, and what is still unpaid. Click **Confirm payment**.
7. Go to **Reports**, optionally pick a month and a service area, and click **Export CSV**.

### Try credit and carry-forward

Starting from "Sample Resident" and bill `B0001` (PHP 1,358.90):

1. Record a payment of **1500.00**. The bill is Paid, **PHP 141.10** is kept as credit, and the Dashboard's **Credit held** card shows it.
2. On **Readings & Billing**, choose Sample Resident again. Set the month to **December 2026**; the previous reading fills in as 145.00. Enter a current reading of 155 (10 m³), and preview. The minimum charge of PHP 218.40 is reduced by the PHP 141.10 credit, leaving **PHP 77.30** to pay. Save it and the credit is used up.
3. Instead of paying 1500.00 in step 1, try paying only **1000.00**. The bill stays Partial with PHP 358.90 unpaid, and that amount shows as **Balance forward** on the next month's bill.

The practice example only loads when there are no customers yet. Because your data is now saved, it will not load again on a later run. To start over, close the app and delete `cowd_data.json`.

## The screens

| Screen | What it does |
|---|---|
| **Dashboard** | Six summary cards: active customers, water billed, total billed, collections, outstanding, and credit held. Also has the practice example button. |
| **Customers & Meters** | Add, edit, and search customers (double-click a row to edit it). Each has an account ID, name, classification, **service area**, optional business type, and a meter (ID and size). The meter sizes offered depend on the service area chosen. "Remove / deactivate" marks the account inactive but keeps its billing history and any credit. |
| **Tariffs** | View, add, edit, and remove rate schedules: service area, classification, meter size, first and last month, minimum charge, included volume, and brackets. A blank last month means the schedule is ongoing. Double-click a row to edit it, or select it and use **Edit tariff** or **Remove tariff**. Removing a tariff does not change saved bills. |
| **Readings & Billing** | Choose a customer, then a billing month and year. The previous reading updates from the customer's latest bill before the selected month, or is cleared if there is none. Enter the readings, preview, then save. New bills must still be later than the account's latest bill. |
| **Payments & History** | Filter bills by customer or month, view the full itemized statement, and record payments. The month filter lists the months that have bills. |
| **Reports** | Totals per classification (customers, usage, billed, collected, balance) for a chosen month and service area, with CSV export. |

## Billing months

Pick the billing month with the **month dropdown and year box** on Readings & Billing. The year box offers this year and the next five, plus any year already used by a bill or tariff, and you can also type any four-digit year.

The built-in rates start in January 2026 and have **no end date**, so any month from January 2026 onward can be billed. Billing a month before the first tariff fails with the usual "exactly one matching tariff" error. To bill earlier months, add tariffs for them on the **Tariffs** screen.

## Service areas

COWD publishes a separate rate table for each area. Every customer belongs to one, and is billed only from that area's table.

| Service area | Meter sizes with rates | Source note |
|---|---|---|
| **Main Service Area** | 1/2", 3/4", 1", 1 1/2", 2", 3", 4", 10" | Published schedule, effective 1 May 2014 |
| **Outside Main Service Area** | 1/2", 3/4", 1", 1 1/2", 2", 3", 4" (no 10") | Published schedule, effective date not stated |

A customer's meter size must exist in their area's table. For example, a 10 inch meter can be set up in the Main Service Area but not Outside Main Service Area.

Residential and Government accounts share one published rate group in both areas. Commercial accounts use the "Commercial / Industrial" group. There is no separate Industrial class, so set up industrial customers as Commercial.

## How a bill is calculated

1. **Usage** = current reading − previous reading, in cubic meters (m³). The current reading cannot be lower than the previous one. For an account that already has bills, the previous reading must equal the **last bill's current reading**, and the month must be later than that account's latest bill.
2. The app finds the one tariff that matches the customer's service area, classification, meter size, and billing month. If none or more than one match, it shows an error.
3. Every bill starts with a **minimum charge** that covers the first 10 m³.
4. Usage beyond that is charged by bracket, each with its own rate per m³.
5. If the customer has **credit** from an earlier overpayment, it is applied to the new bill automatically when you save it.

Rates per m³ for 1/2 inch Residential and Government accounts:

| Usage range | Main Service Area | Outside Main Service Area |
|---|---|---|
| First 10 m³ | Covered by the PHP 218.40 minimum | Covered by the PHP 238.40 minimum |
| 11–20 m³ | PHP 30.55 | PHP 32.55 |
| 21–30 m³ | PHP 31.85 | PHP 33.85 |
| 31–40 m³ | PHP 33.65 | PHP 35.65 |
| 41 m³ and up | PHP 36.00 | PHP 38.00 |

Example, 45 m³ in the Main Service Area: 218.40 + (10 × 30.55) + (10 × 31.85) + (10 × 33.65) + (5 × 36.00) = **PHP 1,358.90**.

The same usage Outside Main Service Area: 238.40 + (10 × 32.55) + (10 × 33.85) + (10 × 35.65) + (5 × 38.00) = **PHP 1,448.90**.

Commercial rates are higher: Main Service Area brackets are 61.10, 63.70, 67.30, and 72.00, and Outside Main Service Area brackets are 65.10, 67.70, 71.30, and 76.00. Larger meters have higher minimum charges. See the **Tariffs** screen for every value.

An account can only have one bill per month. A saved bill keeps the rates it was created with, so editing a tariff later does not change past bills.

## Payments, credit, and balance forward

- A payment goes to the customer's **oldest unpaid bill first**, then the next oldest, and so on. It does not matter which bill you selected when you clicked Record payment. The dialog suggests the **total due through the selected bill** (that bill plus any earlier unpaid bills).
- A payment smaller than what is owed leaves the remainder on the bill (status *Partial*). The unpaid amount appears as **Balance forward** on the customer's next bill, and the statement's **Total due** adds it to the new charges.
- A payment equal to what is owed marks the bills *Paid*.
- A payment larger than what is owed settles every unpaid bill and the extra is **kept as account credit**. Nothing is handed back as change.
- Credit is applied automatically to the **next bill you save** for that customer. If the credit is more than the bill, the rest stays on the account for the following month. Credit used on a bill shows as a "Credit applied" line and in the notes under the statement.
- A bill preview shows the credit that would be applied, but the credit is only used when you save.
- If a customer pays when nothing is owed, the whole amount becomes credit.
- On the Dashboard, **Collections** counts cash applied to bills plus credit used on bills. Credit that has not been used yet is not counted as collected, and appears under **Credit held** instead.

## Reports and CSV export

The **Reports** screen can be filtered by billing month and by service area ("All months" and "All areas" show everything). The month list contains the months that have bills. Exporting writes the rows currently shown, and the CSV includes a "Billing month" and a "Service area" column so it is clear what each file covers.

## Saved data

- Data is written to `cowd_data.json` (in the same folder as the program) every time you add or change something. Writes go to a temporary file first and then replace the real file, so a crash in the middle of a save cannot damage it.
- You can open the file in any text editor. Money is stored as text, such as `"1358.90"`, so cents stay exact.
- **Back up** by copying the file. **Start over** by closing the app and deleting it.
- If the file is damaged or from a different version, the app shows a warning, renames it to `cowd_data.json.bad` so it is not overwritten, and starts with empty records.
- If the program cannot write the file (for example, a read-only folder), it shows an error and your changes stay in memory only until you close the app.

## Limits of this version

- **Rates start in 2026.** Earlier months need tariffs added on the **Tariffs** screen.
- One bill per account per month, and no bill deletion or editing after saving.
- Readings must continue from the last saved bill, so a replaced meter (whose reading starts again from a lower number) is not supported.
- Taxes and penalties are not included.
- Only one user and one computer: the JSON file is not meant to be shared or edited by several people at once.

## Changing the built-in rates

In `rates.py`, the `RATE_TABLES` section holds the published rates, one entry per service area:

- `sizes` is the list of meter sizes the area has rates for.
- `minimums` lists the minimum charge for each size, in the same order as `sizes`.
- `brackets` holds the rate brackets, written as `upper=rate` pairs ending with `*=rate`.
- `note` is the source text shown in the Tariffs table.

The built-in rates are copied into `cowd_data.json` the first time the app runs with no save file. After that, editing `rates.py` does **not** change saved data. To use new built-in rates, delete `cowd_data.json` (which also erases your customers and bills), or edit the tariffs on the **Tariffs** screen instead.

## Changes in this version

This version fixes a data-loss bug, tightens the reading checks and tidies the Tariffs screen. These files were updated:

| File | What changed |
|---|---|
| `ui.py` | **Tariffs screen:** new **Remove tariff** button (with a confirmation), and double-clicking a tariff or customer row now opens it for editing. **Tables and scroll bars:** column headings and scroll bars no longer turn white when the mouse is over them. **Add/Edit tariff:** classification and meter size are now dropdowns. **Readings & Billing:** the optional alert threshold was removed. **Bug fix:** *Save bill* now saves `cowd_data.json` straight away. Before, a new bill was only written to disk by the next payment, customer or tariff change, so closing the app right after saving a bill lost it. Also added a dialog for unexpected errors, which used to appear only in the console. |
| `billing.py` | New `Records.remove_tariff`. A new bill's previous reading must equal the account's last saved current reading, and its month must be later than the account's latest bill. This stops gaps and out-of-order months in the meter history. |
| `test_billing.py` | Includes 25 tests, with regression coverage for date-aware reading lookup and the chronological billing rule. |
| `README.md` | This section, the new reading rule, the new limit, the `Receipt` class and the test count. |
| `.gitignore` | New file. |

`main.py`, `rates.py` and `storage.py` are unchanged. Saved `cowd_data.json` files from the earlier version still load.

## Notes for the instructor review

- The Main Service Area rates were checked against the published table (including the 3 inch Residential and 1 inch Commercial minimums that were previously flagged), and all values match.
- The Outside Main Service Area table does not state an effective date, so none is shown. On its published 3 inch and 4 inch Residential rows, the 31–40 m³ rate (35.65) is printed in a shifted column. It is treated as the 31–40 m³ rate, like the other rows. Confirm this against the original.
- Treating the first 10 m³ as covered by the minimum charge matches the main table's layout, where the first bracket starts at 11 m³.
- The built-in tariffs have no end date because the published tables do not give one. If COWD publishes a new table, add it as a new tariff with a first month, and set the old one's last month to the month before.
- Credit and balance forward are tracked per customer, not per bill. Payments are allocated oldest-first, which is the usual utility convention.
- Use fictional data only.
