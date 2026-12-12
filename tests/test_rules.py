# AI-assisted (ChatGPT), checked by me
# Unit tests for Aavaram Travels SeatBook 1.0.
# Expected results are based on SRS requirements R1-R10.
# Known defects are linked to existing Bug_Log IDs.
# Confirmed defects use strict expected failure markers.

from datetime import date, timedelta

import pytest

from sut.rules import (
    RuleError,
    seat_fare,
    validate_age,
    validate_name,
    validate_phone,
    validate_email,
    validate_passengers,
    check_travel_date,
    promo_discount,
    price,
    refund_percent,
    refund_amount,
)

pytestmark = pytest.mark.unit


# R5 - Passenger fare boundaries

@pytest.mark.parametrize(
    "age, expected",
    [
        (5, 440),
        (11, 440),
        (12, 880),
        (25, 880),
        (59, 880),
        pytest.param(
            60, 660,
            marks=pytest.mark.xfail(
                reason="BUG-07 Age 60 charged adult fare",
                strict=True,
                raises=AssertionError,
            ),
        ),
        (61, 660),
        (99, 660),
    ],
)
def test_seat_fare(age, expected):
    assert seat_fare(880, age) == expected


# R3 - Age validation

@pytest.mark.parametrize("age", [5, 25, 99])
def test_valid_age(age):
    validate_age(age)


@pytest.mark.parametrize("age", [4, 100, 25.5, "25", True])
def test_invalid_age(age):
    with pytest.raises(RuleError) as exc:
        validate_age(age)

    assert exc.value.code == "INVALID_AGE"


# R3 - Passenger name validation

@pytest.mark.parametrize(
    "name",
    ["Ar", "Arun Kumar", "A. Arun Kumar", "A" * 40],
)
def test_valid_name(name):
    validate_name(name)


@pytest.mark.parametrize(
    "name",
    ["A", "Arun123", "Arun@Kumar", "A" * 41, "     "],
)
def test_invalid_name(name):
    with pytest.raises(RuleError) as exc:
        validate_name(name)

    assert exc.value.code == "INVALID_NAME"


# R4 - Mobile number validation

@pytest.mark.parametrize(
    "phone",
    [
        "6123456789",
        "7123456789",
        "8123456789",
        "9123456789",
    ],
)
def test_valid_phone(phone):
    validate_phone(phone)


@pytest.mark.parametrize(
    "phone",
    [
        "1234567890",
        "987654321",
        "98765432101",
        "98765abcde",
        pytest.param(
            "5123456789",
            marks=pytest.mark.xfail(
                reason="BUG-09 Mobile starting with 5 accepted",
                strict=True,
                raises=pytest.fail.Exception,
            ),
        ),
    ],
)
def test_invalid_phone(phone):
    with pytest.raises(RuleError) as exc:
        validate_phone(phone)

    assert exc.value.code == "INVALID_PHONE"


# R4 - Optional email validation

@pytest.mark.parametrize(
    "email",
    ["", None, "arun@example.com"],
)
def test_valid_email(email):
    validate_email(email)


@pytest.mark.parametrize(
    "email",
    ["arungmail.com", "arun@", "arun@example"],
)
def test_invalid_email(email):
    with pytest.raises(RuleError) as exc:
        validate_email(email)

    assert exc.value.code == "INVALID_EMAIL"


# R3 - Passenger count boundaries

def make_passengers(count):
    return [
        {"name": "Arun Kumar", "age": 25, "seat": i + 3}
        for i in range(count)
    ]


@pytest.mark.parametrize("count", [1, 6])
def test_valid_passenger_count(count):
    validate_passengers(make_passengers(count))


@pytest.mark.parametrize("count", [0, 7])
def test_invalid_passenger_count(count):
    with pytest.raises(RuleError) as exc:
        validate_passengers(make_passengers(count))

    assert exc.value.code == "INVALID_PASSENGER_COUNT"


# R3 - Seat number boundaries

@pytest.mark.parametrize("seat", [0, 41])
def test_invalid_seat_number(seat):
    passengers = [
        {"name": "Arun Kumar", "age": 25, "seat": seat}
    ]

    with pytest.raises(RuleError) as exc:
        validate_passengers(passengers)

    assert exc.value.code == "INVALID_SEAT"


def test_duplicate_seat():
    passengers = [
        {"name": "Arun Kumar", "age": 25, "seat": 3},
        {"name": "Ravi Kumar", "age": 30, "seat": 3},
    ]

    with pytest.raises(RuleError) as exc:
        validate_passengers(passengers)

    assert exc.value.code == "INVALID_SEAT"


# R1 - Travel date boundaries

@pytest.mark.parametrize(
    "offset",
    [
        0,
        1,
        29,
        pytest.param(
            30,
            marks=pytest.mark.xfail(
                reason="BUG-08 Maximum valid travel date rejected",
                strict=True,
                raises=RuleError,
            ),
        ),
    ],
)
def test_valid_travel_date(offset):
    today = date(2026, 12, 15)
    travel_date = today + timedelta(days=offset)

    check_travel_date(travel_date, today)


@pytest.mark.parametrize("offset", [-1, 31])
def test_invalid_travel_date(offset):
    today = date(2026, 12, 15)
    travel_date = today + timedelta(days=offset)

    with pytest.raises(RuleError) as exc:
        check_travel_date(travel_date, today)

    assert exc.value.code == "DATE_OUT_OF_RANGE"


# R6 - Promo code validation and calculation

@pytest.mark.parametrize(
    "code, subtotal, first_booking, expected",
    [
        (None, 880, True, 0),
        ("", 880, True, 0),
        ("AAVARAM10", 880, True, 88),
        (" AAVARAM10 ", 880, True, 88),
        ("AAVARAM10", 1500, True, 150),
        ("FIRST50", 500, True, 50),
        ("FIRST50", 520, True, 50),
        pytest.param(
            "AAVARAM10", 1760, True, 150,
            marks=pytest.mark.xfail(
                reason="BUG-02 Promo discount exceeds Rs.150",
                strict=True,
                raises=AssertionError,
            ),
        ),
        pytest.param(
            "aavaram10", 880, True, 88,
            marks=pytest.mark.xfail(
                reason="BUG-03 Lowercase promo rejected",
                strict=True,
                raises=RuleError,
            ),
        ),
        pytest.param(
            " aavaram10 ", 880, True, 88,
            marks=pytest.mark.xfail(
                reason="BUG-03 Lowercase promo rejected",
                strict=True,
                raises=RuleError,
            ),
        ),
    ],
)
def test_promo_discount(code, subtotal, first_booking, expected):
    assert promo_discount(
        code, subtotal, first_booking
    ) == expected


@pytest.mark.parametrize(
    "code, subtotal, first_booking, error_code",
    [
        ("INVALID10", 880, True, "INVALID_PROMO"),
        ("FIRST50", 499, True, "PROMO_NOT_APPLICABLE"),
        ("FIRST50", 880, False, "PROMO_NOT_APPLICABLE"),
    ],
)
def test_invalid_promo(code, subtotal, first_booking, error_code):
    with pytest.raises(RuleError) as exc:
        promo_discount(code, subtotal, first_booking)

    assert exc.value.code == error_code


# R5-R7 - Pricing, GST and Flexi fee

def test_adult_price():
    result = price(880, [25])

    assert result["subtotal"] == 880
    assert result["discount"] == 0
    assert result["gst"] == 44
    assert result["total"] == 924


def test_mixed_passenger_price():
    result = price(880, [25, 8, 65])

    assert result["lines"] == [880, 440, 660]
    assert result["subtotal"] == 1980
    assert result["gst"] == 99
    assert result["total"] == 2079


def test_gst_half_up_rounding():
    result = price(520, [65])

    assert result["subtotal"] == 390
    assert result["gst"] == 20
    assert result["total"] == 410


def test_first50_two_children():
    result = price(
        520, [8, 10],
        promo="FIRST50",
        first_booking=True,
    )

    assert result["subtotal"] == 520
    assert result["discount"] == 50
    assert result["gst"] == 24
    assert result["total"] == 494


def test_flexi_fee_per_booking():
    result = price(880, [25, 30], flexi=True)

    assert result["subtotal"] == 1760
    assert result["gst"] == 88
    assert result["flexi_fee"] == 99
    assert result["total"] == 1947


def test_promo_with_flexi():
    result = price(
        880, [25],
        promo="AAVARAM10",
        flexi=True,
    )

    assert result["discount"] == 88
    assert result["taxable"] == 792
    assert result["gst"] == 40
    assert result["flexi_fee"] == 99
    assert result["total"] == 931


# R10 - Refund decision table and boundaries

@pytest.mark.parametrize(
    "hours, flexi, operator_cancelled, expected",
    [
        (49, False, False, 90),
        (48, False, False, 90),
        (47.99, False, False, 75),
        (24, False, False, 75),
        (23.99, False, False, 50),
        (6, False, False, 50),
        (5.99, False, False, 0),
        (48, True, False, 100),
        (24, True, False, 100),
        (6, True, False, 100),
        pytest.param(
            5.99, True, False, 0,
            marks=pytest.mark.xfail(
                reason="BUG-10 Incorrect Flexi refund below six hours",
                strict=True,
                raises=AssertionError,
            ),
        ),
        (2, False, True, 100),
        (2, True, True, 100),
    ],
)
def test_refund_percent(
    hours, flexi, operator_cancelled, expected
):
    assert refund_percent(
        hours, flexi, operator_cancelled
    ) == expected


def test_refund_amount_30_hours():
    booking_price = price(880, [25])

    assert refund_amount(
        booking_price, 30, False, False
    ) == 693


def test_flexi_refund_excludes_fee():
    booking_price = price(880, [25], flexi=True)

    assert refund_amount(
        booking_price, 12, True, False
    ) == 924


def test_operator_refund_includes_flexi_fee():
    booking_price = price(880, [25], flexi=True)

    assert refund_amount(
        booking_price, 2, True, True
    ) == 1023