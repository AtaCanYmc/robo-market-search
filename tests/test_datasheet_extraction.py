from hashlib import sha256
from pathlib import Path

import pytest

from robo_market_service.component_alternatives import catalog_component
from robo_market_service.datasheets import extract_datasheet

TEXT = (Path(__file__).parent / "fixtures/datasheets/hc00-text.txt").read_text()
URL = "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf"


def test_recommended_limits_pin_table_and_applications_have_line_provenance():
    result = extract_datasheet(TEXT, "SN74HC00D", URL)
    assert result.status == "complete"
    assert (result.min_supply_v, result.max_supply_v) == (2, 6)
    assert result.pinout == catalog_component("SN74HC00D").pinout
    assert result.content_sha256 == sha256(TEXT.encode()).hexdigest()
    assert result.applications
    for item in result.evidence:
        assert TEXT.splitlines()[item.line - 1].strip() == item.text
    assert all("0 0 7" not in item.text for item in result.evidence)


@pytest.mark.parametrize(
    "text",
    [
        "SN74HC00D\nAbsolute Maximum Ratings\nVCC Supply voltage 0 0 7 V",
        "SN74HC00D\n6.3 Recommended Operating Conditions\nSee diagram only",
    ],
)
def test_unsupported_or_missing_data_stays_partial(text):
    result = extract_datasheet(text, "SN74HC00D", URL)
    assert result.status == "partial" and result.min_supply_v is None and result.pinout is None


@pytest.mark.parametrize("replacement,field", [("VCC Supply voltage 2 5 7 V", "supply_range"), ("1B 1 2 Input", "pinout")])
def test_disagreement_is_reported_without_replacing_reviewed_catalog(replacement, field):
    text = (
        TEXT.replace("VCC Supply voltage 2 5 6 V", replacement)
        if field == "supply_range"
        else TEXT.replace("1A 1 2 Input", replacement)
    )
    result = extract_datasheet(text, "SN74HC00D", URL)
    if field:
        assert result.status == "conflict" and field in result.conflicts
    assert catalog_component("SN74HC00D").max_supply_v == 6


@pytest.mark.parametrize(
    "mpn,url,text",
    [
        ("UNKNOWN", URL, TEXT),
        ("SN74HC00D", "http://127.0.0.1/private", TEXT),
        ("SN74HC04D", URL, TEXT),
        ("SN74HC00D", URL, "another device"),
        ("SN74HC00D", URL, "x" * 200001),
    ],
)
def test_wrong_source_identity_and_oversized_text_are_rejected(mpn, url, text):
    with pytest.raises(ValueError):
        extract_datasheet(text, mpn, url)


def test_oversized_rows_and_invalid_pin_indices_cannot_be_complete():
    text = TEXT.replace("VCC Supply voltage 2 5 6 V", "VCC " + " " * 10000)
    assert extract_datasheet(text, "SN74HC00D", URL).status == "partial"
    result = extract_datasheet(TEXT.replace("VCC 14 20 Supply", "VCC 0 20 Supply"), "SN74HC00D", URL)
    assert result.status == "conflict" and result.pinout is None


def test_match_datasheet_offers_connects_to_component_matching_engine():
    from fastapi.testclient import TestClient

    from robo_market_api.app.main import app
    from robo_market_search.shared.models import Product
    from robo_market_service.datasheets import match_datasheet_offers

    extraction = extract_datasheet(TEXT, "SN74HC00D", URL)
    exact_offer = Product(
        name="Texas Instruments SN74HC00D SOIC-14 6V Quad NAND",
        price=14.0,
        currency="TL",
        url="https://www.ozdisan.com/sn74hc00d",
        store="Ozdisan",
        mpn="SN74HC00D",
        manufacturer="Texas Instruments",
        package="SOIC-14",
        specifications={"voltage_v": 6.0},
    )
    wrong_pkg = Product(
        name="SN74HC00D TSSOP-14",
        price=12.0,
        currency="TL",
        url="https://www.robotistan.com/sn74hc00d-tssop",
        store="Robotistan",
        mpn="SN74HC00D",
        package="TSSOP-14",
    )
    matches = match_datasheet_offers(extraction, [exact_offer, wrong_pkg])
    assert matches[0].match_type == "exact"
    assert matches[0].requires_review is False
    assert matches[0].evidence["datasheet"]["status"] == "complete"
    assert matches[1].match_type == "different"

    # Conflicting datasheet extraction must never auto-approve as exact
    conflict_extraction = extract_datasheet(
        TEXT.replace("VCC Supply voltage 2 5 6 V", "VCC Supply voltage 2 5 7 V"), "SN74HC00D", URL
    )
    conflict_matches = match_datasheet_offers(conflict_extraction, [exact_offer])
    assert conflict_matches[0].match_type == "ambiguous"
    assert conflict_matches[0].requires_review is True

    # REST endpoint smoke test
    resp = TestClient(app).post(
        "/api/v1/datasheets/match",
        json={
            "mpn": "SN74HC00D",
            "source_url": URL,
            "text": TEXT,
            "offers": [
                {
                    "name": exact_offer.name,
                    "price": exact_offer.price,
                    "currency": "TL",
                    "url": exact_offer.url,
                    "store": exact_offer.store,
                    "mpn": exact_offer.mpn,
                    "manufacturer": exact_offer.manufacturer,
                    "package": exact_offer.package,
                    "specifications": {"voltage_v": 6.0},
                }
            ],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["match_type"] == "exact"
    assert body[0]["requires_review"] is False
