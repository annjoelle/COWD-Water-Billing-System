"""
COWD billing logic (no GUI): input helpers and the model classes
Customer, Meter and Tariff, plus a Records container for customers and tariffs.
Python 3.10+ standard library only.

Later steps add the Billing and Payment classes and the bill/payment methods on Records.
"""

import re
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
MAIN_AREA = "Main Service Area"
OUTSIDE_AREA = "Outside Service Area"
SERVICE_AREAS = (MAIN_AREA, OUTSIDE_AREA)
ONGOING = "9999-12"          # a tariff's last month when it has no end date


# ---------------------------------------------------------------- helpers
def number(text):
    try:
        value = Decimal(text.strip())
        if value.is_finite() and ZERO <= value <= 999999999 and value == value.quantize(CENT):
            return value.quantize(CENT)
    except InvalidOperation:
        pass
    raise ValueError("Enter a nonnegative number with at most two decimal places.")


def month(text):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", text):
        raise ValueError("Enter a billing month in YYYY-MM format.")
    date.fromisoformat(text + "-01")
    return text


def required(value, label):
    if not value:
        raise ValueError(f"Enter {label}.")
    return value


def peso(value):
    return f"PHP {value:,.2f}"


# ---------------------------------------------------------------- customers and meters
class Customer:
    def __init__(self, account, name, classification, business, area=MAIN_AREA):
        self.account = account
        self.name = name
        self.classification = classification
        self.business = business
        self.area = area
        self.meter = None
        self.active = True


class Meter:
    def __init__(self, meter_id, size):
        self.meter_id = meter_id
        self.size = size

    def consumption(self, previous, current):
        if current < previous:
            raise ValueError("The current reading must be at least the previous reading.")
        return current - previous


# ---------------------------------------------------------------- tariffs and rate tables
class Tariff:
    def __init__(self, classification, size, start, end, minimum, included, brackets, source,
                 area=MAIN_AREA):
        self.area = area
        self.classification = classification
        self.size = size
        self.start = start
        self.end = end
        self.minimum = minimum
        self.included = included
        self.brackets = tuple(brackets)
        self.source = source

    def itemize(self, usage):
        charges = [(f"Minimum charge (covers {self.included:f} m³)", self.minimum)]
        lower = self.included
        for upper, rate in self.brackets:
            end = usage if upper is None else min(usage, upper)
            units = end - lower
            if units > 0:
                charge = (units * rate).quantize(CENT, rounding=ROUND_HALF_UP)
                charges.append((f"{units:f} m³ × {peso(rate)} per m³", charge))
            if upper is not None:
                lower = upper
        return charges


def describe(tariff):
    parts = []
    for upper, rate in tariff.brackets:
        limit = "*" if upper is None else f"{upper:f}"
        parts.append(f"{limit}={rate:f}")
    return ", ".join(parts)


def parse_brackets(text, lower):
    brackets = []
    entries = text.split(",")
    for index, entry in enumerate(entries):
        if entry.count("=") != 1:
            raise ValueError("Use upper=rate pairs, ending with *=rate.")
        limit, price = entry.split("=")
        rate = number(price)
        if limit.strip() == "*":
            if index != len(entries) - 1:
                raise ValueError("The open-ended bracket must come last.")
            brackets.append((None, rate))
        else:
            upper = number(limit)
            if upper <= lower:
                raise ValueError("Bracket limits must increase above the included volume.")
            brackets.append((upper, rate))
            lower = upper
    if brackets[-1][0] is not None:
        raise ValueError("End the brackets with *=rate.")
    return brackets


# ---------------------------------------------------------------- records
class Records:
    def __init__(self):
        self.customers = []
        self.tariffs = []

    def customer(self, account):
        for customer in self.customers:
            if customer.account == account.upper():
                return customer
        raise ValueError("Choose an existing account.")

    def save_tariff(self, tariff, replace=None):
        for existing in self.tariffs:
            if existing is replace:
                continue
            if (existing.area == tariff.area
                    and existing.classification.casefold() == tariff.classification.casefold()
                    and existing.size.casefold() == tariff.size.casefold()
                    and existing.start <= tariff.end and tariff.start <= existing.end):
                raise ValueError("A rate profile already covers part of that period.")
        if replace is None:
            self.tariffs.append(tariff)
        else:
            self.tariffs[self.tariffs.index(replace)] = tariff
