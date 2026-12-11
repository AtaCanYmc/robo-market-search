from dataclasses import replace

import pytest

from robo_market_service import component_alternatives as compatibility

compare = compatibility.compare_components


def test_datasheet_candidates_match_package_pinout_and_supply():
    comparison = compare("TI SN74HC595DR SOIC-16", 3.3)
    assert comparison.status == "matched"
    assert comparison.reference.mpn == "SN74HC595D"
    assert {part.mpn for part in comparison.candidates} == {"CD74HC595M", "74HC595D"}
    assert all(part.min_supply_v <= 3.3 <= part.max_supply_v for part in comparison.candidates)
    assert all(
        part.package == comparison.reference.package and part.pinout == comparison.reference.pinout
        for part in comparison.candidates
    )
    assert {part.manufacturer for part in comparison.candidates} == {"Texas Instruments", "Nexperia"}
    assert comparison.reference.pinout[7] == "GND"
    assert comparison.reference.pinout[15] == "VCC"


@pytest.mark.parametrize(
    ("identifier", "expected"),
    [
        ("74HC595 DIP", "unknown_part"),
        ("SN74HC595DW", "unknown_part"),
        ("SN74HC595D / 74HC595PW", "ambiguous_part"),
        ("SN74HC595D SN74HC595DW", "ambiguous_part"),
        ("SN74HC595D DIP-16", "ambiguous_part"),
        ("SN74HC595D SOIC-16 7.5 mm", "ambiguous_part"),
        ("SN74HC595D breakout board", "ambiguous_part"),
    ],
)
def test_ambiguous_parts_and_packages_never_yield_guesses(identifier, expected):
    result = compare(identifier, None)
    assert result.status == expected
    assert result.candidates == ()


def test_hct_is_not_substituted_for_hc_at_five_volts():
    reference = compare("74HCT14D", 3.3)
    assert reference.status == "voltage_outside_reference"
    assert reference.reference.min_supply_v == 4.5
    assert compare("74HCT14D", 5).status == "no_match"
    assert {part.mpn for part in compare("SN74HC14D", 5).candidates} == {"74HC14D"}


def test_dip_and_tssop_variants_stay_in_their_own_package():
    assert [part.mpn for part in compare("SN74HC595N", 5).candidates] == ["CD74HC595E"]
    assert [part.mpn for part in compare("SN74HC595PW", 5).candidates] == ["74HC595PW"]


def test_pin_mapping_and_recommended_range_are_independent_gates(monkeypatch):
    valid = compatibility.CATALOG[1]
    wrong_pin_order = replace(valid, mpn="PIN-SWAP", pinout=tuple(reversed(valid.pinout)))
    limited_voltage = replace(valid, mpn="NARROW-RANGE", min_supply_v=3, max_supply_v=5)
    monkeypatch.setattr(compatibility, "CATALOG", (*compatibility.CATALOG, wrong_pin_order, limited_voltage))

    assert "PIN-SWAP" not in {part.mpn for part in compare("SN74HC595D", 5).candidates}
    assert "NARROW-RANGE" not in {part.mpn for part in compare("SN74HC595D", None).candidates}
    assert "NARROW-RANGE" in {part.mpn for part in compare("SN74HC595D", 5).candidates}
    assert "NARROW-RANGE" not in {part.mpn for part in compare("SN74HC595D", 5.5).candidates}
