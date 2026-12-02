"""
COWD JSON storage: save and load a Records object. Python standard library only.

Money and readings are stored as strings (for example "1358.90") so cents stay exact.
Saves go to a temporary file first and then replace the real file, so a crash in the
middle of a save cannot leave a half-written cowd_data.json.
"""

import json
import os
from decimal import Decimal, InvalidOperation

from billing import Billing, Customer, Meter, Payment, Records, Tariff

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cowd_data.json")
VERSION = 1


# ---------------------------------------------------------------- records -> dict
def customer_to_dict(customer):
    meter = customer.meter
    return {"account": customer.account, "name": customer.name,
            "classification": customer.classification, "business": customer.business,
            "area": customer.area, "active": customer.active, "credit": str(customer.credit),
            "meter": None if meter is None else {"meter_id": meter.meter_id, "size": meter.size}}


def tariff_to_dict(tariff):
    return {"area": tariff.area, "classification": tariff.classification, "size": tariff.size,
            "start": tariff.start, "end": tariff.end, "minimum": str(tariff.minimum),
            "included": str(tariff.included), "source": tariff.source,
            "brackets": [[None if upper is None else str(upper), str(rate)]
                         for upper, rate in tariff.brackets]}


def bill_to_dict(bill):
    return {"bill_id": bill.bill_id, "account": bill.account, "name": bill.name,
            "classification": bill.classification, "area": bill.area, "meter_id": bill.meter_id,
            "size": bill.size, "period": bill.period, "source": bill.source,
            "rate_description": bill.rate_description, "previous": str(bill.previous),
            "current": str(bill.current), "usage": str(bill.usage),
            "charges": [[label, str(amount)] for label, amount in bill.charges],
            "total": str(bill.total),
            "payments": [{"applied": str(p.applied), "source": p.source} for p in bill.payments]}


def to_dict(records):
    return {"version": VERSION,
            "customers": [customer_to_dict(c) for c in records.customers],
            "tariffs": [tariff_to_dict(t) for t in records.tariffs],
            "bills": [bill_to_dict(b) for b in records.bills]}


# ---------------------------------------------------------------- dict -> records
def customer_from_dict(data):
    customer = Customer(data["account"], data["name"], data["classification"],
                        data["business"], data["area"])
    customer.active = data["active"]
    customer.credit = Decimal(data["credit"])
    if data["meter"] is not None:
        customer.meter = Meter(data["meter"]["meter_id"], data["meter"]["size"])
    return customer


def tariff_from_dict(data):
    brackets = [(None if upper is None else Decimal(upper), Decimal(rate))
                for upper, rate in data["brackets"]]
    return Tariff(data["classification"], data["size"], data["start"], data["end"],
                  Decimal(data["minimum"]), Decimal(data["included"]), brackets,
                  data["source"], data["area"])


def bill_from_dict(data):
    return Billing.restore(
        bill_id=data["bill_id"], account=data["account"], name=data["name"],
        classification=data["classification"], area=data["area"], meter_id=data["meter_id"],
        size=data["size"], period=data["period"], source=data["source"],
        rate_description=data["rate_description"], previous=Decimal(data["previous"]),
        current=Decimal(data["current"]), usage=Decimal(data["usage"]),
        charges=[(label, Decimal(amount)) for label, amount in data["charges"]],
        total=Decimal(data["total"]),
        payments=[Payment(Decimal(p["applied"]), p["source"]) for p in data["payments"]])


def from_dict(data):
    records = Records()
    records.customers = [customer_from_dict(c) for c in data["customers"]]
    records.tariffs = [tariff_from_dict(t) for t in data["tariffs"]]
    records.bills = [bill_from_dict(b) for b in data["bills"]]
    return records


# ---------------------------------------------------------------- files
def save(records, path=SAVE_PATH):
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(to_dict(records), file, indent=2, ensure_ascii=False)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, path)


def load(path=SAVE_PATH):
    """Return the saved Records, or None when there is no save file yet.
    Raises ValueError when the file exists but cannot be understood."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
        if data.get("version") != VERSION:
            raise ValueError(f"Unsupported save file version: {data.get('version')!r}.")
        return from_dict(data)
    except (KeyError, TypeError, AttributeError, InvalidOperation) as error:
        raise ValueError(f"The save file is damaged ({error!r}).") from error


def set_aside(path=SAVE_PATH):
    """Rename an unreadable save file so the next save cannot overwrite it.
    Returns the new file name, or '' if the file could not be renamed."""
    kept = path + ".bad"
    try:
        os.replace(path, kept)
    except OSError:
        return ""
    return kept
