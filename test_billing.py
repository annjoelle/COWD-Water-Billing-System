"""
Tests for the billing logic, rates and JSON storage (no Tkinter needed).
Run from this folder with:  python -m unittest -v
"""

import os
import tempfile
import unittest
from decimal import Decimal as D

import rates
import storage
from billing import (MAIN_AREA, ONGOING, OUTSIDE_AREA, Customer, Meter, Records, Tariff, ZERO,
                     parse_brackets, parse_label, period_label)


def new_records():
    records = Records()
    rates.seed_tariffs(records)
    return records


def add_customer(records, account="A1", area=MAIN_AREA, classification="Residential"):
    customer = Customer(account, f"Test {account}", classification, "N/A", area)
    customer.meter = Meter(f"M-{account}", "1/2 inch")
    records.customers.append(customer)
    return customer


class BillCalculation(unittest.TestCase):
    def test_published_example_both_areas(self):
        records = new_records()
        main = add_customer(records, "A1", MAIN_AREA)
        outside = add_customer(records, "A2", OUTSIDE_AREA)
        self.assertEqual(records.build_bill(main, "2026-11", D("100"), D("145")).total, D("1358.90"))
        self.assertEqual(records.build_bill(outside, "2026-11", D("100"), D("145")).total, D("1448.90"))

    def test_minimum_charge_covers_first_10_m3(self):
        records = new_records()
        customer = add_customer(records)
        self.assertEqual(records.build_bill(customer, "2026-11", D("0"), D("10")).total, D("218.40"))

    def test_reading_cannot_go_backwards(self):
        records = new_records()
        customer = add_customer(records)
        with self.assertRaises(ValueError):
            records.build_bill(customer, "2026-11", D("50"), D("40"))

    def test_one_bill_per_month(self):
        records = new_records()
        customer = add_customer(records)
        records.issue(customer, "2026-11", D("0"), D("10"))
        with self.assertRaises(ValueError):
            records.issue(customer, "2026-11", D("10"), D("20"))


class DatesAndTariffs(unittest.TestCase):
    def test_seeded_tariffs_have_no_end_date(self):
        self.assertTrue(all(t.end == ONGOING for t in new_records().tariffs))

    def test_future_years_can_be_billed(self):
        records = new_records()
        customer = add_customer(records)
        for period in ("2027-01", "2031-03", "2060-12"):
            self.assertEqual(records.build_bill(customer, period, D("0"), D("10")).total, D("218.40"))

    def test_months_before_the_rates_start_are_refused(self):
        records = new_records()
        customer = add_customer(records)
        with self.assertRaises(ValueError):
            records.build_bill(customer, "2025-12", D("0"), D("10"))

    def test_ongoing_tariff_blocks_overlap(self):
        records = new_records()
        clash = Tariff("Residential", "1/2 inch", "2030-01", "2030-12", D("1"), D("10"),
                       parse_brackets("20=1,*=2", D("10")), "test", MAIN_AREA)
        with self.assertRaises(ValueError):
            records.save_tariff(clash)

    def test_month_labels(self):
        self.assertEqual(period_label("2027-01"), "January 2027")
        self.assertEqual(parse_label("January 2027"), "2027-01")
        self.assertEqual(parse_label("All months"), "")
        self.assertEqual(parse_label(""), "")

    def test_previous_reading_comes_from_latest_bill(self):
        records = new_records()
        customer = add_customer(records)
        self.assertIsNone(records.last_reading("A1"))
        records.issue(customer, "2026-11", D("100"), D("145"))
        records.issue(customer, "2026-12", D("145"), D("160"))
        self.assertEqual(records.last_reading("A1"), D("160"))


    def test_backdated_reading_ignores_same_month_newer_bills_and_other_accounts(self):
        records = new_records()
        customer = add_customer(records)
        other = add_customer(records, "A2")
        records.issue(customer, "2026-09", D("90"), D("100"))
        records.issue(customer, "2026-10", D("100"), D("120"))
        records.issue(customer, "2026-12", D("120"), D("160"))
        records.issue(other, "2026-11", D("200"), D("240"))
        self.assertEqual(records.last_reading("A1", before_period="2026-11"), D("120"))
        self.assertEqual(records.last_reading("A1", before_period="2026-12"), D("120"))
        self.assertEqual(records.last_reading("A1", before_period="2027-01"), D("160"))
        self.assertIsNone(records.last_reading("A1", before_period="2026-09"))

    def test_backdated_billing_and_discontinuous_readings_remain_rejected(self):
        records = new_records()
        customer = add_customer(records)
        records.issue(customer, "2026-12", D("140"), D("160"))
        with self.assertRaisesRegex(ValueError, "Bill a later month"):
            records.build_bill(customer, "2026-11", D("100"), D("140"))
        with self.assertRaisesRegex(ValueError, "Bill a later month"):
            records.issue(customer, "2026-11", D("100"), D("140"))
        with self.assertRaisesRegex(ValueError, "previous reading must match"):
            records.issue(customer, "2027-01", D("150"), D("170"))
        self.assertEqual(len(records.bills), 1)


class CreditAndCarryForward(unittest.TestCase):
    def setUp(self):
        self.records = new_records()
        self.customer = add_customer(self.records)
        self.nov = self.records.issue(self.customer, "2026-11", D("100"), D("145"))   # 1358.90

    def test_underpayment_is_carried_to_next_bill(self):
        self.records.receive_payment(self.customer, D("1000.00"))
        self.assertEqual(self.nov.status(), "Partial")
        dec = self.records.issue(self.customer, "2026-12", D("145"), D("155"))        # 218.40
        self.assertEqual(self.records.earlier_balance(dec), D("358.90"))
        self.assertEqual(self.records.outstanding("A1"), D("577.30"))

    def test_overpayment_becomes_credit(self):
        receipt = self.records.receive_payment(self.customer, D("1500.00"))
        self.assertEqual(receipt.applied, D("1358.90"))
        self.assertEqual(receipt.kept, D("141.10"))
        self.assertEqual(self.customer.credit, D("141.10"))
        self.assertEqual(self.nov.status(), "Paid")

    def test_credit_is_applied_to_next_bill(self):
        self.records.receive_payment(self.customer, D("1500.00"))
        dec = self.records.issue(self.customer, "2026-12", D("145"), D("155"))        # 218.40
        self.assertEqual(dec.paid_by("Credit"), D("141.10"))
        self.assertEqual(dec.balance(), D("77.30"))
        self.assertEqual(dec.status(), "Partial")
        self.assertEqual(self.customer.credit, ZERO)

    def test_credit_larger_than_bill_carries_on(self):
        self.records.receive_payment(self.customer, D("2000.00"))                     # 641.10 credit
        dec = self.records.issue(self.customer, "2026-12", D("145"), D("155"))
        self.assertEqual(dec.status(), "Paid")
        self.assertEqual(self.customer.credit, D("422.70"))

    def test_payment_goes_to_oldest_bill_first(self):
        dec = self.records.issue(self.customer, "2026-12", D("145"), D("155"))        # 218.40
        plan, kept = self.records.plan_payment("A1", D("1400.00"))
        self.assertEqual([(b.bill_id, a) for b, a in plan],
                         [(self.nov.bill_id, D("1358.90")), (dec.bill_id, D("41.10"))])
        self.assertEqual(kept, ZERO)
        self.records.receive_payment(self.customer, D("1400.00"))
        self.assertEqual(self.nov.status(), "Paid")
        self.assertEqual(dec.balance(), D("177.30"))

    def test_plan_does_not_change_anything(self):
        self.records.plan_payment("A1", D("5000.00"))
        self.assertEqual(self.nov.balance(), D("1358.90"))
        self.assertEqual(self.customer.credit, ZERO)

    def test_payment_with_nothing_owed_is_all_credit(self):
        self.records.receive_payment(self.customer, D("1358.90"))
        self.records.receive_payment(self.customer, D("100.00"))
        self.assertEqual(self.customer.credit, D("100.00"))

    def test_zero_payment_is_rejected(self):
        with self.assertRaises(ValueError):
            self.records.receive_payment(self.customer, ZERO)


class JsonStorage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "cowd_data.json")

    def sample(self):
        records = new_records()
        customer = add_customer(records, "A1")
        add_customer(records, "A2", OUTSIDE_AREA)
        records.issue(customer, "2026-11", D("100"), D("145"))
        records.receive_payment(customer, D("1500.00"))            # leaves 141.10 credit
        records.issue(customer, "2026-12", D("145"), D("155"))     # uses the credit
        records.receive_payment(customer, D("1000.00"))            # more than owed: new credit
        return records

    def test_round_trip(self):
        original = self.sample()
        storage.save(original, self.path)
        loaded = storage.load(self.path)
        self.assertEqual([c.credit for c in loaded.customers], [c.credit for c in original.customers])
        self.assertEqual([(c.account, c.area, c.meter.size if c.meter else None) for c in loaded.customers],
                         [(c.account, c.area, c.meter.size if c.meter else None) for c in original.customers])
        for old, new in zip(original.bills, loaded.bills):
            self.assertEqual((new.bill_id, new.period, new.total, new.balance(), new.status()),
                             (old.bill_id, old.period, old.total, old.balance(), old.status()))
            self.assertEqual(new.charges, old.charges)
            self.assertEqual([(p.applied, p.source) for p in new.payments],
                             [(p.applied, p.source) for p in old.payments])
        self.assertEqual([(t.brackets, t.end, t.minimum) for t in loaded.tariffs],
                         [(t.brackets, t.end, t.minimum) for t in original.tariffs])

    def test_loaded_records_keep_working(self):
        storage.save(self.sample(), self.path)
        loaded = storage.load(self.path)
        customer = loaded.customer("A1")
        bill = loaded.issue(customer, "2027-01", D("155"), D("200"))
        self.assertEqual(bill.bill_id, "B0003")
        self.assertEqual(bill.total, D("1358.90"))

    def test_no_temporary_file_is_left_behind(self):
        storage.save(new_records(), self.path)
        self.assertFalse(os.path.exists(self.path + ".tmp"))

    def test_missing_file_means_start_fresh(self):
        self.assertIsNone(storage.load(self.path))

    def test_damaged_file_is_rejected_and_set_aside(self):
        for text in ("{not json", '{"version": 99}', '{"version": 1}', "[]"):
            with open(self.path, "w", encoding="utf-8") as file:
                file.write(text)
            with self.assertRaises(ValueError):
                storage.load(self.path)
        self.assertEqual(storage.set_aside(self.path), self.path + ".bad")
        self.assertFalse(os.path.exists(self.path))
        self.assertTrue(os.path.exists(self.path + ".bad"))


if __name__ == "__main__":
    unittest.main()
