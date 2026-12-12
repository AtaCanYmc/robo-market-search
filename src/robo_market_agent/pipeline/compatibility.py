"""
Step 3: Hardware Compatibility Validator Step
"""

from collections.abc import Generator

from robo_market_agent.models.agent_models import BOM, CompatibilityReport
from robo_market_agent.pipeline.base import BasePipelineStep
from robo_market_agent.prompts import get_prompt


class CompatibilityCheckerStep(BasePipelineStep[BOM, CompatibilityReport]):
    """
    Step 3: Validate electrical voltage, current, pinout, and pin compatibility across BOM.
    """

    def _prompt(self, input_data: BOM) -> str:
        template = get_prompt("compatibility_check.txt")
        return template.format(bom_json=input_data.model_dump_json(indent=2))

    def execute(self, input_data: BOM) -> CompatibilityReport:
        return self.llm.generate_structured(self._prompt(input_data), CompatibilityReport, get_prompt("system.txt"))

    def stream(self, input_data: BOM) -> Generator[str, None, CompatibilityReport]:
        return (yield from self.llm.stream_structured(self._prompt(input_data), CompatibilityReport, get_prompt("system.txt")))
