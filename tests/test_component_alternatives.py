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


def test_expanded_builtin_families_match_across_manufacturers():
    assert {p.mpn for p in compare("SN74HC08D", 5).candidates} == {"74HC08D"}
    assert {p.mpn for p in compare("SN74HC32D", 5).candidates} == {"74HC32D"}
    assert {p.mpn for p in compare("LM358DR", 12).candidates} == {"LM358DT", "LM358DG"}
    assert {p.mpn for p in compare("AMS1117-3.3", 5).candidates} == {"LM1117IMPX-3.3", "LD1117S33TR"}
    assert {p.mpn for p in compare("NE555DR", 9).candidates} == {"NE555DT"}


def test_dynamic_catalog_json_registration_and_validation(tmp_path):
    import json

    from fastapi.testclient import TestClient

    from robo_market_api.app.main import app

    catalog_file = tmp_path / "custom_catalog.json"
    catalog_file.write_text(
        json.dumps(
            [
                {
                    "mpn": "TL072CDR",
                    "manufacturer": "Texas Instruments",
                    "family": "tl072_dual_jfet_opamp",
                    "logic": "ANALOG",
                    "package": "SOIC-8 (3.9 mm, 1.27 mm pitch)",
                    "pinout": ["OUT1", "IN1-", "IN1+", "VCC-", "IN2+", "IN2-", "OUT2", "VCC+"],
                    "min_supply_v": 7.0,
                    "max_supply_v": 36.0,
                    "datasheet_url": "https://www.ti.com/lit/ds/symlink/tl072.pdf",
                },
                {
                    "mpn": "TL072IDT",
                    "manufacturer": "STMicroelectronics",
                    "family": "tl072_dual_jfet_opamp",
                    "logic": "ANALOG",
                    "package": "SOIC-8 (3.9 mm, 1.27 mm pitch)",
                    "pinout": ["OUT1", "IN1-", "IN1+", "VCC-", "IN2+", "IN2-", "OUT2", "VCC+"],
                    "min_supply_v": 7.0,
                    "max_supply_v": 36.0,
                    "datasheet_url": "https://www.st.com/resource/en/datasheet/tl072.pdf",
                },
            ]
        ),
        encoding="utf-8",
    )

    try:
        added = compatibility.load_catalog_json(catalog_file)
        assert added == 2
        assert {p.mpn for p in compare("TL072CDR", 15).candidates} == {"TL072IDT"}

        resp = TestClient(app).get("/api/v1/alternatives/catalog")
        assert resp.status_code == 200
        body = resp.json()
        assert body["count"] >= 43
        assert "tl072_dual_jfet_opamp" in body["families"]
    finally:
        compatibility.unregister_component("TL072CDR")
        compatibility.unregister_component("TL072IDT")
