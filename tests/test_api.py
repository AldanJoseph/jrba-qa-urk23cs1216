# AI-assisted (ChatGPT), checked by me
# API tests for Aavaram Travels SeatBook 1.0.
# Expected results are based on the SRS.
# Existing fixtures reset the application before each test.
# Confirmed defects use strict xfail markers.

import re

import pytest
import requests

from conftest import set_clock

pytestmark = pytest.mark.api

TRIP_ID = "MDU-MAS-20261220"
TIMEOUT = 5


# Shared API helpers

def get(base_url, path, **kwargs):
    return requests.get(
        base_url + path,
        timeout=TIMEOUT,
        **kwargs,
    )


def post(base_url, path, **kwargs):
    return requests.post(
        base_url + path,
        timeout=TIMEOUT,
        **kwargs,
    )


def assert_error(response, status, code):
    assert response.status_code == status, response.text

    assert "application/json" in response.headers.get(
        "Content-Type", ""
    )

    body = response.json()

    assert body["error"] == code
    assert isinstance(body["message"], str)
    assert body["message"].strip()


def booking_payload(
    seat=3,
    phone="9876543211",
    promo=None,
    flexi=False,
):
    return {
        "trip_id": TRIP_ID,
        "passengers": [
            {
                "name": "Arun Kumar",
                "age": 25,
                "seat": seat,
            }
        ],
        "phone": phone,
        "email": "arun@example.com",
        "promo": promo,
        "flexi": flexi,
    }


def create_booking(base_url, **kwargs):
    response = post(
        base_url,
        "/api/bookings",
        json=booking_payload(**kwargs),
    )

    assert response.status_code == 201, response.text

    booking = response.json()

    assert re.fullmatch(r"AV\d{6}", booking["pnr"])
    assert booking["status"] == "CONFIRMED"

    return booking


def search_trips(
    base_url,
    frm="Madurai",
    to="Chennai",
    travel_date="2026-12-20",
):
    return get(
        base_url,
        "/api/trips",
        params={
            "from": frm,
            "to": to,
            "date": travel_date,
        },
    )


def get_taken_seats(base_url):
    response = get(
        base_url,
        f"/api/trips/{TRIP_ID}/seats",
    )

    assert response.status_code == 200, response.text

    return response.json()["taken"]


# R1 - Trip search

@pytest.mark.parametrize(
    "frm, to",
    [
        ("Madurai", "Chennai"),
        ("madurai", "chennai"),
        (" Madurai ", " Chennai "),
    ],
)
def test_trip_search(base_url, frm, to):
    response = search_trips(base_url, frm, to)

    assert response.status_code == 200, response.text

    trips = response.json()["trips"]

    assert len(trips) == 1
    assert trips[0]["trip_id"] == TRIP_ID
    assert trips[0]["fare"] == 880
    assert trips[0]["from"] == "Madurai"
    assert trips[0]["to"] == "Chennai"
    assert trips[0]["date"] == "2026-12-20"


def test_no_matching_trips(base_url):
    response = search_trips(
        base_url,
        "Chennai",
        "Bengaluru",
    )

    assert response.status_code == 200
    assert response.json()["trips"] == []


@pytest.mark.parametrize(
    "travel_date",
    [
        "2026-12-15",
        "2027-01-13",
        pytest.param(
            "2027-01-14",
            marks=pytest.mark.xfail(
                reason="BUG-08 Maximum valid travel date rejected",
                strict=True,
                raises=AssertionError,
            ),
        ),
    ],
)
def test_valid_travel_dates(base_url, travel_date):
    response = search_trips(
        base_url,
        travel_date=travel_date,
    )

    assert response.status_code == 200, response.text

    trips = response.json()["trips"]

    assert len(trips) == 1
    assert trips[0]["date"] == travel_date


@pytest.mark.parametrize(
    "travel_date",
    [
        "2026-12-14",
        "2027-01-15",
    ],
)
def test_invalid_travel_dates(base_url, travel_date):
    response = search_trips(
        base_url,
        travel_date=travel_date,
    )

    assert_error(
        response,
        400,
        "DATE_OUT_OF_RANGE",
    )


def test_invalid_date_format(base_url):
    response = search_trips(
        base_url,
        travel_date="20-12-2026",
    )

    assert_error(response, 400, "INVALID_DATE")


# R2 - Seat availability

def test_reserved_and_booked_seats(base_url):
    response = get(
        base_url,
        f"/api/trips/{TRIP_ID}/seats",
    )

    assert response.status_code == 200

    body = response.json()

    assert body["trip_id"] == TRIP_ID
    assert body["total"] == 40
    assert set(body["taken"]) == {1, 2, 9, 10}


# R5 and R7 - Pricing

def test_adult_quote(base_url):
    response = post(
        base_url,
        "/api/quote",
        json=booking_payload(),
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["lines"] == [880]
    assert body["subtotal"] == 880
    assert body["discount"] == 0
    assert body["gst"] == 44
    assert body["flexi_fee"] == 0
    assert body["total"] == 924

    # A quote must not reserve a seat.
    assert 3 not in get_taken_seats(base_url)


# R6 and R7 - Promo and Flexi pricing

def test_quote_with_promo_and_flexi(base_url):
    response = post(
        base_url,
        "/api/quote",
        json=booking_payload(
            promo="AAVARAM10",
            flexi=True,
        ),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["subtotal"] == 880
    assert body["discount"] == 88
    assert body["taxable"] == 792
    assert body["gst"] == 40
    assert body["flexi_fee"] == 99
    assert body["total"] == 931


@pytest.mark.parametrize(
    "promo, phone, error_code",
    [
        (
            "INVALID10",
            "9876543211",
            "INVALID_PROMO",
        ),
        (
            "FIRST50",
            "9876543210",
            "PROMO_NOT_APPLICABLE",
        ),
    ],
)
def test_invalid_promo_response(
    base_url, promo, phone, error_code
):
    response = post(
        base_url,
        "/api/quote",
        json=booking_payload(
            promo=promo,
            phone=phone,
        ),
    )

    assert_error(response, 400, error_code)


# R4 - Mobile validation

@pytest.mark.parametrize(
    "phone",
    [
        "1234567890",
        "987654321",
        pytest.param(
            "5123456789",
            marks=pytest.mark.xfail(
                reason="BUG-09 Mobile starting with 5 accepted",
                strict=True,
                raises=AssertionError,
            ),
        ),
    ],
)
def test_invalid_mobile_response(base_url, phone):
    response = post(
        base_url,
        "/api/quote",
        json=booking_payload(phone=phone),
    )

    assert_error(response, 400, "INVALID_PHONE")


# R8 - Booking creation

def test_successful_booking(base_url):
    booking = create_booking(base_url)

    assert booking["trip_id"] == TRIP_ID
    assert booking["price"]["total"] == 924
    assert booking["passengers"][0]["seat"] == 3
    assert booking["passengers"][0]["fare"] == 880

    assert 3 in get_taken_seats(base_url)


def test_quote_matches_booking_price(base_url):
    payload = booking_payload(
        promo="AAVARAM10",
        flexi=True,
    )

    quote = post(
        base_url,
        "/api/quote",
        json=payload,
    )

    assert quote.status_code == 200

    booking = post(
        base_url,
        "/api/bookings",
        json=payload,
    )

    assert booking.status_code == 201

    assert (
        quote.json()["total"]
        == booking.json()["price"]["total"]
        == 931
    )


@pytest.mark.parametrize("seat", [1, 2, 9, 10])
def test_taken_seat_rejected(base_url, seat):
    before = get_taken_seats(base_url)

    response = post(
        base_url,
        "/api/bookings",
        json=booking_payload(seat=seat),
    )

    assert_error(response, 409, "SEAT_TAKEN")

    assert get_taken_seats(base_url) == before


# R8 - Multiple passenger seat conflict
# Confirmed defect BUG-11: second passenger seat conflict.

@pytest.mark.xfail(
    reason="BUG-11 Already occupied seat accepted for second passenger",
    strict=True,
    raises=AssertionError,
)
def test_second_passenger_taken_seat(base_url):
    before = get_taken_seats(base_url)

    payload = booking_payload(seat=3)

    payload["passengers"].append(
        {
            "name": "Ravi Kumar",
            "age": 30,
            "seat": 9,
        }
    )

    response = post(
        base_url,
        "/api/bookings",
        json=payload,
    )

    assert_error(response, 409, "SEAT_TAKEN")

    assert get_taken_seats(base_url) == before


# R9 - Booking lookup

def test_existing_pnr_lookup(base_url):
    response = get(
        base_url,
        "/api/bookings/AV100001",
    )

    assert response.status_code == 200

    body = response.json()

    assert body["pnr"] == "AV100001"
    assert body["status"] == "CONFIRMED"
    assert body["price"]["total"] == 1848

    assert len(body["passengers"]) == 2


@pytest.mark.xfail(
    reason="BUG-05 Unknown PNR returns HTTP 500",
    strict=True,
    raises=AssertionError,
)
def test_unknown_pnr_lookup(base_url):
    response = get(
        base_url,
        "/api/bookings/AV999999",
    )

    assert_error(
        response,
        404,
        "BOOKING_NOT_FOUND",
    )


# R8-R10 - Complete booking lifecycle

def test_booking_cancellation_lifecycle(base_url):
    booking = create_booking(base_url)
    pnr = booking["pnr"]

    assert 3 in get_taken_seats(base_url)

    lookup = get(
        base_url,
        f"/api/bookings/{pnr}",
    )

    assert lookup.status_code == 200
    assert lookup.json()["status"] == "CONFIRMED"

    # Exactly 30 hours before departure.
    set_clock(
        base_url,
        "2026-12-19T15:30:00",
    )

    cancelled = post(
        base_url,
        f"/api/bookings/{pnr}/cancel",
    )

    assert cancelled.status_code == 200

    body = cancelled.json()

    assert body["status"] == "CANCELLED"
    assert body["refund_percent"] == 75
    assert body["refund"] == 693

    assert 3 not in get_taken_seats(base_url)

    lookup = get(
        base_url,
        f"/api/bookings/{pnr}",
    )

    assert lookup.status_code == 200
    assert lookup.json()["status"] == "CANCELLED"

    repeated = post(
        base_url,
        f"/api/bookings/{pnr}/cancel",
    )

    assert_error(
        repeated,
        409,
        "ALREADY_CANCELLED",
    )


# R10 - Refund boundaries

def test_flexi_refund_at_six_hours(base_url):
    booking = create_booking(
        base_url,
        flexi=True,
    )

    assert booking["price"]["total"] == 1023

    set_clock(
        base_url,
        "2026-12-20T15:30:00",
    )

    response = post(
        base_url,
        f"/api/bookings/{booking['pnr']}/cancel",
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "CANCELLED"
    assert body["refund_percent"] == 100
    assert body["refund"] == 924


@pytest.mark.xfail(
    reason="BUG-10 Incorrect Flexi refund below six hours",
    strict=True,
    raises=AssertionError,
)
def test_flexi_refund_below_six_hours(base_url):
    booking = create_booking(
        base_url,
        flexi=True,
    )

    set_clock(
        base_url,
        "2026-12-20T15:31:00",
    )

    response = post(
        base_url,
        f"/api/bookings/{booking['pnr']}/cancel",
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "CANCELLED"
    assert body["refund_percent"] == 0
    assert body["refund"] == 0


def test_cancel_after_departure(base_url):
    booking = create_booking(base_url)

    set_clock(
        base_url,
        "2026-12-20T21:31:00",
    )

    response = post(
        base_url,
        f"/api/bookings/{booking['pnr']}/cancel",
    )

    assert_error(
        response,
        400,
        "TRIP_DEPARTED",
    )

    assert 3 in get_taken_seats(base_url)


# R8 - Operator cancelled trip

def test_operator_cancelled_trip_booking(base_url):
    hook = post(
        base_url,
        "/api/_test/operator-cancel",
        json={"trip_id": TRIP_ID},
    )

    assert hook.status_code == 200
    assert hook.json()["operator_cancelled"] is True

    response = post(
        base_url,
        "/api/bookings",
        json=booking_payload(),
    )

    assert_error(
        response,
        409,
        "TRIP_CANCELLED",
    )

    assert 3 not in get_taken_seats(base_url)


# R10 - Operator cancellation refund

def test_operator_cancellation_full_refund(base_url):
    booking = create_booking(
        base_url,
        flexi=True,
    )

    hook = post(
        base_url,
        "/api/_test/operator-cancel",
        json={"trip_id": TRIP_ID},
    )

    assert hook.status_code == 200

    set_clock(
        base_url,
        "2026-12-20T19:30:00",
    )

    response = post(
        base_url,
        f"/api/bookings/{booking['pnr']}/cancel",
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "CANCELLED"
    assert body["refund_percent"] == 100
    assert body["refund"] == 1023

    assert 3 not in get_taken_seats(base_url)


# R13 - API error response structure

def test_invalid_json_response(base_url):
    response = post(
        base_url,
        "/api/quote",
        data="{invalid json",
        headers={
            "Content-Type": "application/json"
        },
    )

    assert_error(
        response,
        400,
        "INVALID_JSON",
    )


def test_missing_search_field(base_url):
    response = get(
        base_url,
        "/api/trips",
        params={
            "from": "Madurai",
            "date": "2026-12-20",
        },
    )

    assert_error(
        response,
        400,
        "MISSING_FIELD",
    )


def test_unknown_trip_seats(base_url):
    response = get(
        base_url,
        "/api/trips/AAA-BBB-20261220/seats",
    )

    assert_error(
        response,
        404,
        "TRIP_NOT_FOUND",
    )