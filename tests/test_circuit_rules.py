from dataclasses import replace

import pytest

from robo_market_agent.models.agent_models import BOM, CompatibilityReport
from robo_market_agent.pipeline.compatibility import CompatibilityCheckerStep
from robo_market_agent.providers import MockLLMProvider
from robo_market_service.circuit import CircuitPart, CircuitSpec, LogicLevels, SignalConnection, evaluate_circuit


def circuit():
    # Synthetic guaranteed limits for rule tests, not manufacturer specifications.
    levels = LogicLevels(
        5,
        vil_max_v=1,
        vih_min_v=3.5,
        vol_max_v=0.2,
        voh_min_v=4.5,
        input_min_v=0,
        input_max_v=5.5,
        output_min_v=0,
        output_max_v=5,
        max_output_ma=4,
    )
    return CircuitSpec(
        [CircuitPart("U1", "SN74HC00D", 5, levels), CircuitPart("U2", "74HC00D", 5, levels)],
        [SignalConnection("U1", 3, "U2", 1, 1)],
    )


def codes(report):
    return {f.code for f in report.findings}


def test_explicit_valid_circuit_and_rule_bounds():
    report = evaluate_circuit(circuit())
    assert report.status == "compatible" and report.checked_connections == 1
    assert not report.findings


@pytest.mark.parametrize(
    "change,code",
    [
        ({"supply_v": 12}, "supply_range"),
        ({"supply_v": None}, "missing_supply"),
        ({"mpn": "SN74HC00DW"}, "unknown_part"),
        ({"levels": None}, "missing_logic_limits"),
        ({"levels": LogicLevels(3.3)}, "conditions_mismatch"),
    ],
)
def test_unknown_and_out_of_range_data_never_passes(change, code):
    spec = circuit()
    report = evaluate_circuit(replace(spec, parts=[replace(spec.parts[0], **change), spec.parts[1]]))
    assert code in codes(report)
    assert report.status != "compatible"


@pytest.mark.parametrize(
    "attribute,value,code",
    [
        ("voh_min_v", 3, "logic_high"),
        ("vol_max_v", 1.5, "logic_low"),
        ("output_max_v", 6, "input_overvoltage"),
        ("output_min_v", -0.3, "input_undervoltage"),
    ],
)
def test_high_low_and_voltage_envelopes_are_separate_gates(attribute, value, code):
    spec = circuit()
    source = replace(spec.parts[0], levels=replace(spec.parts[0].levels, **{attribute: value}))
    result = evaluate_circuit(replace(spec, parts=[source, spec.parts[1]]))
    assert result.status == "incompatible" and code in codes(result)
    assert result.findings[0].sources


@pytest.mark.parametrize("source_pin,target_pin", [(1, 1), (3, 3), (7, 1), (3, 14), (99, 1)])
def test_pin_direction_power_pins_and_pin_count(source_pin, target_pin):
    result = evaluate_circuit(replace(circuit(), connections=[SignalConnection("U1", source_pin, "U2", target_pin, 1)]))
    assert result.status == "incompatible" and "pin_direction" in codes(result)


def test_fanout_current_is_aggregated_per_output_pin():
    spec = circuit()
    edges = [SignalConnection("U1", 3, "U2", 1, 3), SignalConnection("U1", 3, "U2", 2, 3)]
    result = evaluate_circuit(replace(spec, connections=edges))
    assert "drive_current" in codes(result)
    assert result.status == "incompatible"
    edges[1] = replace(edges[1], current_ma=None)
    assert evaluate_circuit(replace(spec, connections=edges)).status == "unknown"


def test_empty_unknown_limits_and_multiple_drivers_are_explicit():
    spec = circuit()
    assert evaluate_circuit(replace(spec, connections=[])).status == "unknown"
    unknown = replace(spec.parts[0], levels=LogicLevels(5))
    assert evaluate_circuit(replace(spec, parts=[unknown, spec.parts[1]])).status == "unknown"
    other = CircuitPart("U3", "SN74HC00D", 5, spec.parts[0].levels)
    result = evaluate_circuit(CircuitSpec([*spec.parts, other], [*spec.connections, SignalConnection("U3", 3, "U2", 1, 1)]))
    assert result.status == "incompatible" and "multiple_drivers" in codes(result)


@pytest.mark.parametrize(
    "factory",
    [
        lambda: CircuitPart("U1", "x", float("nan")),
        lambda: LogicLevels(float("inf")),
        lambda: LogicLevels(5, vil_max_v=4, vih_min_v=2),
        lambda: LogicLevels(5, voh_min_v=6, output_max_v=5),
        lambda: SignalConnection("U1", 0, "U2", 1),
        lambda: SignalConnection("U1", 1, "U2", 1, -1),
        lambda: CircuitSpec([CircuitPart("U1", "x"), CircuitPart("U1", "y")]),
        lambda: CircuitSpec([CircuitPart("U1", "x")], [SignalConnection("U1", 1, "missing", 1)]),
    ],
)
def test_invalid_circuit_inputs_are_rejected(factory):
    with pytest.raises(ValueError):
        factory()


def test_agent_json_and_stream_cannot_override_a_rule_failure():
    spec = circuit()
    spec = replace(spec, parts=[replace(spec.parts[0], supply_v=12), spec.parts[1]])
    llm_report = CompatibilityReport(is_compatible=True)
    step = CompatibilityCheckerStep(MockLLMProvider({"CompatibilityReport": llm_report}))
    bom = BOM(project_name="demo")
    report = step.execute(bom, circuit=spec)
    assert not report.is_compatible and report.deterministic.status == "incompatible"
    stream = step.stream(bom, circuit=spec)
    try:
        while True:
            next(stream)
    except StopIteration as end:
        assert end.value.deterministic == report.deterministic
        assert not end.value.is_compatible
    assert llm_report.is_compatible and not llm_report.issues
    assert step.execute(bom).deterministic is None


def test_provider_cannot_claim_a_deterministic_check_without_a_circuit():
    from robo_market_service.circuit import CircuitReport

    forged = CompatibilityReport(is_compatible=True, deterministic=CircuitReport("compatible", [], 1))
    report = CompatibilityCheckerStep(MockLLMProvider({"CompatibilityReport": forged})).execute(BOM(project_name="demo"))
    assert report.deterministic is None
