
# AI-assisted (ChatGPT), checked by me
# UI tests for SeatBook using Playwright.
# Expected results follow the SRS.
# Existing fixtures reset the application before each test.
# Confirmed defects use strict xfail markers.

import re
import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


def search(page, frm="Madurai"):
    page.goto("/")
    expect(page.get_by_test_id("version")).to_have_text("v1.0.0")
    page.get_by_test_id("from").fill(frm)
    page.get_by_test_id("to").fill("Chennai")
    page.get_by_test_id("date").fill("2026-12-20")
    page.get_by_test_id("search-btn").click()


def open_seats(page):
    search(page)
    expect(page.get_by_test_id("trip-card")).to_have_count(1)
    page.get_by_test_id("select-trip").click()
    expect(page.get_by_test_id("seat-map")).to_be_visible()


# R1
def test_search_available_bus(page):
    search(page)
    card = page.get_by_test_id("trip-card")
    expect(card).to_have_count(1)
    expect(card).to_contain_text("Madurai")
    expect(card).to_contain_text("Chennai")
    expect(card).to_contain_text("Rs. 880")


# R2
def test_maximum_six_seats(page):
    open_seats(page)
    for seat in range(3, 9):
        page.get_by_test_id(f"seat-{seat}").click()
    page.get_by_test_id("seat-11").click()
    expect(page.get_by_test_id("seat-msg")).to_have_text("You can select up to 6 seats.")
    expect(page.get_by_test_id("passengers").locator(".pax")).to_have_count(6)
    expect(page.get_by_test_id("name-11")).to_have_count(0)


# R7, R8, R11
@pytest.mark.xfail(
    reason="BUG-12 Incorrect confirmation help email",
    strict=True,
    raises=AssertionError,
)
def test_booking_confirmation(page):
    open_seats(page)
    page.get_by_test_id("seat-3").click()
    page.get_by_test_id("name-3").fill("Arun Kumar")
    page.get_by_test_id("age-3").fill("25")
    page.get_by_test_id("phone").fill("9876543211")
    page.get_by_test_id("quote-btn").click()
    expect(page.get_by_test_id("total")).to_have_text("Rs. 924")
    page.get_by_test_id("book-btn").click()
    expect(page.get_by_test_id("confirmation")).to_be_visible()
    expect(page.get_by_test_id("pnr")).to_have_text(re.compile(r"^AV\d{6}$"))
    expect(page.get_by_test_id("paid")).to_have_text("Rs. 924")
    expect(page.get_by_test_id("helpline")).to_have_text(
        "Need help? Email us at help@aavaram.example \u2013 we reply within 24 hours."
    )


# R12
@pytest.mark.xfail(
    reason="BUG-13 User-entered HTML interpreted as markup",
    strict=True,
    raises=AssertionError,
)
def test_search_input_rendered_as_text(page):
    frm = "<b>Madurai</b>"
    search(page, frm)
    msg = page.get_by_test_id("search-msg")
    expect(msg).to_have_text(f"No buses found from {frm} to Chennai on 2026-12-20.")
    expect(msg.locator("b")).to_have_count(0)
