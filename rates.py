"""
COWD rate tables and the tariff seeding function. Edit RATE_TABLES here when new
rates are published. PRACTICE/REFERENCE ONLY: replace with your instructor-approved matrix.
"""

from decimal import Decimal

from billing import MAIN_AREA, ONGOING, OUTSIDE_AREA, Tariff, parse_brackets

# ---------------------------------------------------------------- tariff seed data
# Two published COWD rate tables, one per service area (see RATE_TABLES below).
# Residential and Government share one published rate group; Commercial has its own
# (the published tables say "Residential / Government" and "Commercial / Industrial").
# The brackets are written "upper=rate"; each one starts where the last ended, and the
# first 10 m³ are covered by the minimum charge. Edit or add tariffs in the Tariffs screen.
CLASSIFICATIONS = ("Residential", "Government", "Commercial")
METER_SIZES = ("1/2 inch", "3/4 inch", "1 inch", "1 1/2 inches", "2 inches",
               "3 inches", "4 inches", "10 inches")
REFERENCE_FIRST, REFERENCE_LAST = "2026-01", ONGOING     # the published rates have no end date
REFERENCE_URL = ("https://cowd.gov.ph/profile_content/eyJpdiI6Iml3dFQzYSt6SDlFSlEwbnk1djI3SGc9PSIsInZhbHVlIjoiMVZlQVVxYUVRWjRYNk1rYTBsVXV1Zz09IiwibWFjIjoiNDZhNzg2ZmYwOWY3MzIyOTA4OTU4MzU1NGM3YTNjMzNlNjRhZDVkNjJjMGJkYmEyMDdkZDRiYTZlMWZkMTJhNCIsInRhZyI6IiJ9")
INCLUDED = Decimal("10")
# One entry per service area. "minimums" are PHP minimum charges listed in the order of "sizes";
# "brackets" are upper=rate pairs for the 11-20, 21-30, 31-40 and 41-and-up m³ ranges.
RATE_TABLES = {
    MAIN_AREA: {
        "sizes": METER_SIZES,
        "minimums": {
            "Residential": ("218.40", "349.40", "698.85", "1747.20", "4368.00", "7862.40",
                            "15724.80", "60278.40"),
            "Commercial": ("436.80", "698.80", "1397.70", "3494.40", "8736.00", "15724.80",
                           "31449.60", "120556.80"),
        },
        "brackets": {
            "Residential": "20=30.55,30=31.85,40=33.65,*=36.00",
            "Commercial": "20=61.10,30=63.70,40=67.30,*=72.00",
        },
        "note": "COWD Main Service Area · effective 2014-05-01 · reference profile",
        "link": REFERENCE_URL,
    },
    OUTSIDE_AREA: {
        "sizes": METER_SIZES[:7],                      # the published table stops at 4 inches
        "minimums": {
            "Residential": ("238.40", "381.40", "762.85", "1907.20", "4768.00", "8582.40", "17164.80"),
            "Commercial": ("476.80", "762.80", "1525.70", "3814.40", "9536.00", "17164.80", "34329.60"),
        },
        "brackets": {
            "Residential": "20=32.55,30=33.85,40=35.65,*=38.00",
            "Commercial": "20=65.10,30=67.70,40=71.30,*=76.00",
        },
        "note": "COWD Outside Service Area · reference profile · "
                "effective date not stated",
        "link": None,
    },
}


def seed_tariffs(records, first=REFERENCE_FIRST, last=REFERENCE_LAST):
    for area, table in RATE_TABLES.items():
        source = table["note"] + (f" · {table['link']}" if table["link"] else "")
        for classification in CLASSIFICATIONS:
            group = "Residential" if classification == "Government" else classification
            for size, minimum in zip(table["sizes"], table["minimums"][group]):
                records.save_tariff(Tariff(classification, size, first, last, Decimal(minimum), INCLUDED,
                                           parse_brackets(table["brackets"][group], INCLUDED),
                                           source, area))


def source_name(source):
    """Tariff source text without the long reference link, for on-screen display."""
    return source.removesuffix(f" · {REFERENCE_URL}")
