"""Tests for the Component Matching Engine (RM-02)."""

from robo_market_search.shared.components import CanonicalComponent, evaluate_component_match
from robo_market_search.shared.models import Product


def test_exact_match_when_mpn_manufacturer_package_and_specs_align():
    target = CanonicalComponent(
        identifier="part:esp32-wroom-32",
        mpn="ESP32-WROOM-32",
        manufacturer="Espressif",
        package="SOIC-16",
        specifications={"voltage_v": 3.3},
    )
    offer = Product(
        name="Espressif ESP32-WROOM-32 SOIC-16 3.3V WiFi Module",
        price=145.0,
        currency="TL",
        url="https://www.robotistan.com/esp32-wroom-32",
        store="Robotistan",
        mpn="ESP32-WROOM-32",
        manufacturer="Espressif Systems",
        package="SOIC-16",
    )

    match = evaluate_component_match(target, offer)
    assert match.match_type == "exact"
    assert match.confidence == 1.0
    assert match.requires_review is False
    assert match.component_id == "part:esp32-wroom-32"
    assert match.offer_id == offer.url
    assert match.evidence["conflicts"] == []


def test_title_similarity_alone_never_produces_exact_or_probable():
    target = CanonicalComponent(
        identifier="part:esp32-wroom-32",
        mpn="ESP32-WROOM-32",
    )
    similar_title_offer = Product(
        name="ESP32 Geliştirme Kartı WiFi Bluetooth Modülü",
        price=120.0,
        currency="TL",
        url="https://www.robolinkmarket.com/esp32-kart",
        store="Robolink",
    )

    match = evaluate_component_match(target, similar_title_offer)
    assert match.match_type == "ambiguous"
    assert match.requires_review is True
    assert match.confidence <= 0.45


def test_explicit_mpn_conflict_is_marked_different():
    target = CanonicalComponent(identifier="part:esp32-wroom-32", mpn="ESP32-WROOM-32")
    different_offer = Product(
        name="ESP32-S3-WROOM-1 Modül",
        price=180.0,
        currency="TL",
        url="https://www.robo90.com/esp32-s3",
        store="Robo90",
        mpn="ESP32-S3-WROOM-1",
    )

    match = evaluate_component_match(target, different_offer)
    assert match.match_type == "different"
    assert match.confidence == 0.0
    assert match.requires_review is False
    assert "mpn" in match.evidence["conflicts"]


def test_package_conflict_overrides_matching_mpn():
    target = CanonicalComponent(identifier="part:74hc595-soic", mpn="SN74HC595DR", package="SOIC-16")
    wrong_package = Product(
        name="SN74HC595DR Shift Register TSSOP-16",
        price=12.0,
        currency="TL",
        url="https://www.ozdisan.com/sn74hc595dr-tssop",
        store="Ozdisan",
        mpn="SN74HC595DR",
        package="TSSOP-16",
    )

    match = evaluate_component_match(target, wrong_package)
    assert match.match_type == "different"
    assert "package" in match.evidence["conflicts"]


def test_electrical_spec_conflict_is_marked_different():
    target = CanonicalComponent(
        identifier="part:res-10k-0603",
        package="0603",
        specifications={"resistance_ohm": 10_000.0},
    )
    wrong_value = Product(
        name="1kΩ 0603 SMD Direnç",
        price=1.5,
        currency="TL",
        url="https://www.direnc.net/1k-0603",
        store="Direncnet",
    )

    match = evaluate_component_match(target, wrong_value)
    assert match.match_type == "different"
    assert "spec:resistance_ohm" in match.evidence["conflicts"]


def test_exact_mpn_with_missing_package_is_probable_and_requires_review():
    target = CanonicalComponent(identifier="part:74hc595", mpn="74HC595", package="SOIC-16")
    unconfirmed_pkg = Product(
        name="74HC595 Shift Register Entegre",
        price=9.5,
        currency="TL",
        url="https://www.motorobit.com/74hc595",
        store="Motorobit",
    )

    match = evaluate_component_match(target, unconfirmed_pkg)
    assert match.match_type == "probable"
    assert match.requires_review is True
    assert 0.7 <= match.confidence < 1.0
    assert "package" in match.evidence["missing_attributes"]


def test_passive_component_exact_match_by_si_specs_and_package():
    target = CanonicalComponent(
        identifier="part:res-10k-0603",
        package="0603",
        specifications={"resistance_ohm": 10_000.0, "tolerance_percent": 1.0},
    )
    exact_passive = Product(
        name="10kΩ %1 0603 SMD Direnç",
        price=0.5,
        currency="TL",
        url="https://www.ozdisan.com/10k-1pct-0603",
        store="Ozdisan",
        specifications={"resistance_ohm": 10_000.0, "tolerance_percent": 1.0},
    )

    match = evaluate_component_match(target, exact_passive)
    assert match.match_type == "exact"
    assert match.requires_review is False
    assert match.confidence == 0.95
