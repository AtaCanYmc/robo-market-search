"""
Step 3: Hardware Compatibility Validator Step
"""

from collections.abc import Generator
from typing import Optional

from robo_market_agent.models.agent_models import BOM, CompatibilityIssue, CompatibilityReport, IssueSeverity
from robo_market_agent.pipeline.base import BasePipelineStep
from robo_market_agent.prompts import get_prompt
from robo_market_service.circuit import CircuitSpec, evaluate_circuit


class CompatibilityCheckerStep(BasePipelineStep[BOM, CompatibilityReport]):
    """
    Step 3: Validate electrical voltage, current, pinout, and pin compatibility across BOM.
    """

    def _prompt(self, input_data: BOM) -> str:
        template = get_prompt("compatibility_check.txt")
        return template.format(bom_json=input_data.model_dump_json(indent=2))

    def _check(self, report: CompatibilityReport, circuit: Optional[CircuitSpec]) -> CompatibilityReport:
        report = report.model_copy(deep=True)
        # LLMs cannot self-certify a deterministic result.
        report.deterministic = evaluate_circuit(circuit) if circuit is not None else None
        if report.deterministic is not None:
            for finding in report.deterministic.findings:
                report.issues.append(
                    CompatibilityIssue(
                        severity=IssueSeverity.ERROR if finding.severity == "error" else IssueSeverity.WARNING,
                        affected_components=list(finding.refs),
                        description=f"[{finding.code}] {finding.message}",
                        suggested_fix="Check the stated operating conditions and manufacturer datasheet: "
                        + ", ".join(finding.sources),
                    )
                )
            if report.deterministic.status != "compatible":
                report.is_compatible = False
        if any(issue.severity == IssueSeverity.ERROR for issue in report.issues):
            report.is_compatible = False
        return report

    def execute(self, input_data: BOM, *, circuit: Optional[CircuitSpec] = None) -> CompatibilityReport:
        report = self.llm.generate_structured(self._prompt(input_data), CompatibilityReport, get_prompt("system.txt"))
        return self._check(report, circuit)

    def stream(self, input_data: BOM, *, circuit: Optional[CircuitSpec] = None) -> Generator[str, None, CompatibilityReport]:
        report = yield from self.llm.stream_structured(self._prompt(input_data), CompatibilityReport, get_prompt("system.txt"))
        return self._check(report, circuit)
