"""
COWD billing logic (no GUI): input helpers and the model classes
Customer, Meter, Tariff, Payment and Billing, plus a Records container that validates
readings, computes bills and processes payments. Python 3.10+ standard library only.

storage.py saves and loads these objects. A later step adds the Tkinter screens.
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
        self.credit = ZERO          # overpayments kept for future bills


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


# ---------------------------------------------------------------- payments and bills
class Payment:
    """Money applied to one bill. source is "Cash" or "Credit" (credit from an earlier overpayment)."""

    def __init__(self, applied, source="Cash"):
        self.applied = applied
        self.source = source


class Billing:
    """One computed bill. It copies the customer, meter and tariff details it was
    calculated from, so changing a tariff later never changes a saved bill."""

    def __init__(self, bill_id, customer, period, tariff, previous, current, usage):
        self.bill_id = bill_id
        self.account = customer.account
        self.name = customer.name
        self.classification = customer.classification
        self.area = customer.area
        self.meter_id = customer.meter.meter_id
        self.size = customer.meter.size
        self.period = period
        self.source = tariff.source
        self.rate_description = describe(tariff)
        self.previous = previous
        self.current = current
        self.usage = usage
        self.charges = tariff.itemize(usage)
        self.total = sum((value for _, value in self.charges), ZERO)
        self.payments = []

    @classmethod
    def restore(cls, **fields):
        """Rebuild a saved bill exactly as stored, without recalculating (used by storage.py)."""
        bill = cls.__new__(cls)
        bill.__dict__.update(fields)
        return bill

    def collected(self):
        return sum((payment.applied for payment in self.payments), ZERO)

    def balance(self):
        return self.total - self.collected()

    def status(self):
        if self.balance() == ZERO:
            return "Paid"
        if self.payments:
            return "Partial"
        return "Unpaid"

    def paid_by(self, source):
        return sum((payment.applied for payment in self.payments if payment.source == source), ZERO)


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
class Receipt:
    """Result of a payment: how it was split across bills and how much became credit."""

    def __init__(self, received, allocations, kept):
        self.received = received
        self.allocations = allocations          # [(bill, amount)], oldest bill first
        self.kept = kept
        self.applied = sum((amount for _, amount in allocations), ZERO)


class Records:
    def __init__(self):
        self.customers = []
        self.tariffs = []
        self.bills = []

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

    def build_bill(self, customer, period, previous, current, adjustment=None, bill_id="PREVIEW"):
        """Validate and compute a bill WITHOUT storing it (used by Preview and by issue)."""
        if not customer.active or customer.meter is None:
            raise ValueError("Choose an active customer with an assigned meter.")
        matches = []
        for tariff in self.tariffs:
            if (tariff.area == customer.area
                    and tariff.classification.casefold() == customer.classification.casefold()
                    and tariff.size.casefold() == customer.meter.size.casefold()
                    and tariff.start <= period <= tariff.end):
                matches.append(tariff)
        if len(matches) != 1:
            raise ValueError("Exactly one matching tariff is required for this service area, class, "
                             "meter size, and month.")
        usage = customer.meter.consumption(previous, current)
        bill = Billing(bill_id, customer, period, matches[0], previous, current, usage)
        if adjustment:
            label, value, source = adjustment
            if bill.total + value < ZERO:
                raise ValueError("A credit cannot exceed the current water charge.")
            bill.charges.append((f"{label} ({source})", value))
            bill.total += value
        return bill

    def issue(self, customer, period, previous, current, adjustment=None):
        """Build a bill and save it. An account can have only one bill per month."""
        for bill in self.bills:
            if bill.account == customer.account and bill.period == period:
                raise ValueError("This account already has a bill for that month.")
        bill = self.build_bill(customer, period, previous, current, adjustment,
                               f"B{len(self.bills) + 1:04d}")
        used = min(customer.credit, bill.balance())
        if used > ZERO:                          # credit from earlier overpayments pays first
            bill.payments.append(Payment(used, "Credit"))
            customer.credit -= used
        self.bills.append(bill)
        return bill

    def last_reading(self, account):
        """Current reading on the account's most recent bill, or None if it has none."""
        bills = [bill for bill in self.bills if bill.account == account]
        return max(bills, key=lambda bill: bill.period).current if bills else None

    def unpaid_bills(self, account):
        return sorted((bill for bill in self.bills if bill.account == account and bill.balance() > ZERO),
                      key=lambda bill: (bill.period, bill.bill_id))

    def outstanding(self, account):
        return sum((bill.balance() for bill in self.unpaid_bills(account)), ZERO)

    def earlier_balance(self, bill):
        """Unpaid amount on the account's bills from months before this bill (balance forward)."""
        return sum((earlier.balance() for earlier in self.bills
                    if earlier.account == bill.account and earlier.period < bill.period), ZERO)

    def plan_payment(self, account, received):
        """Split a payment across unpaid bills, oldest first. Nothing is changed.
        Returns ([(bill, amount)], leftover); the leftover would become credit."""
        left, plan = received, []
        for bill in self.unpaid_bills(account):
            if left <= ZERO:
                break
            use = min(left, bill.balance())
            plan.append((bill, use))
            left -= use
        return plan, left

    def receive_payment(self, customer, received):
        """Record cash from a customer: oldest unpaid bill first, any excess kept as credit."""
        if received <= ZERO:
            raise ValueError("Payment must be greater than zero.")
        plan, kept = self.plan_payment(customer.account, received)
        for bill, amount in plan:
            bill.payments.append(Payment(amount, "Cash"))
        customer.credit += kept
        return Receipt(received, plan, kept)
