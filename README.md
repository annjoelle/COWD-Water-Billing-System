# COWD Water Billing

A Python desktop application for a CS112 water billing simulation. This is a reconstruction of the existing application, built step by step. It is not an official billing system, so use fictional data only.

## Progress

| Step | Added |
|---|---|
| 1 | Project scaffold: an empty window |
| 2 | Customer and meter classes, tariff system and rate tables |
| 3 | **Billing computation and validation** (this step) |
| Next | Payments, then storage and the Tkinter screens |

## What earlier steps added

- `Customer` and `Meter` classes. A customer has an account, name, classification, optional business type and **service area** (Main or Outside). A meter has an ID and size, and can compute consumption from two readings (the current reading cannot be below the previous one).
- `Tariff` class. A tariff holds the service area, classification, meter size, first and last month, minimum charge, included volume, rate brackets and source note. `itemize()` turns a usage amount into itemized charges.
- `Records` holds the customers and tariffs. `save_tariff()` blocks overlapping rate profiles for the same area, class and meter size.
- `rates.py` holds the built-in rate tables, one per service area, and `seed_tariffs()`, which loads them (45 tariffs).

Rates have no end date, so a tariff's last month is stored as `9999-12`.

## What this step adds

Bill computation and its validation, still with no screens.

- `Billing` class: one computed bill with its itemized charges and total. It copies the customer, meter and tariff details it used, so editing a tariff later never changes a saved bill.
- `Records.build_bill()` validates and computes a bill **without saving it** (this is what Preview will use):
  1. The customer must be active and have a meter.
  2. Exactly one tariff must match the customer's service area, classification, meter size and billing month. A missing match is an error.
  3. Usage is the current reading minus the previous reading. A current reading below the previous one is an error.
  4. Charges are the minimum (covers the first 10 m³) plus each bracket's units × rate, rounded half up to the cent.
  5. An optional adjustment (label, amount, reference) is added as a separate line. A credit larger than the water charge is refused.
- `Records.issue()` builds the bill and saves it with an ID (`B0001`, `B0002`, ...). An account can have only **one bill per month**. A bill that fails validation is not saved and does not use up an ID.
- `Records.last_reading()` returns the current reading on an account's latest bill, for filling in the next previous reading.

Worked example, 1/2 inch Residential, Main Service Area, 45 m³ (readings 100 to 145):

| Charge | Computation | PHP |
|---|---|---|
| Minimum (first 10 m³) | | 218.40 |
| 11 to 20 m³ | 10 × 30.55 | 305.50 |
| 21 to 30 m³ | 10 × 31.85 | 318.50 |
| 31 to 40 m³ | 10 × 33.65 | 336.50 |
| Above 40 m³ | 5 × 36.00 | 180.00 |
| **Total** | | **1,358.90** |

Not in this step: payments, balances, credit and carry-forward.

## Run it

Python 3.10 or newer with Tkinter, nothing else to install:

```sh
python main.py
```

The window only shows the loaded tariffs and one sample bill. The screens come in a later step.

## Test it (no Tkinter needed)

```sh
python -m unittest -v
```

## Project layout

| File | Contents |
|---|---|
| `main.py` | Entry point. Loads the rate tables and opens the window. |
| `billing.py` | Input helpers and the `Customer`, `Meter`, `Tariff`, `Billing` and `Records` classes, including bill computation and validation. |
| `rates.py` | The built-in rate tables (`RATE_TABLES`) and `seed_tariffs`. Edit this file when new rates are published. |
| `test_billing.py` | Automated tests for the classes, rate tables, bill computation and validation. |

## Changing the built-in rates

In `rates.py`, `RATE_TABLES` has one entry per service area:

- `sizes` is the list of meter sizes the area has rates for.
- `minimums` lists the minimum charge for each size, in the same order as `sizes`.
- `brackets` holds the rate brackets as `upper=rate` pairs ending with `*=rate`. The first 10 m³ are covered by the minimum charge.
- `note` is the source text shown for the tariff.

Residential and Government accounts share one published rate group. Commercial accounts use the "Commercial / Industrial" group.
