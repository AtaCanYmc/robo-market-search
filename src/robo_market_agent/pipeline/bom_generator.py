"""
Step 2: Bill of Materials (BOM) Generator Step
"""

from collections.abc import Generator

from robo_market_agent.models.agent_models import BOM, ProjectRequirements
from robo_market_agent.pipeline.base import BasePipelineStep
from robo_market_agent.prompts import get_prompt


class BOMGeneratorStep(BasePipelineStep[ProjectRequirements, BOM]):
    """
    Step 2: Generate complete hardware Bill of Materials (BOM) from requirements.
    """

    def _prompt(self, input_data: ProjectRequirements) -> str:
        template = get_prompt("generate_bom.txt")
        return template.format(requirements_json=input_data.model_dump_json(indent=2))

    def execute(self, input_data: ProjectRequirements) -> BOM:
        return self.llm.generate_structured(self._prompt(input_data), BOM, get_prompt("system.txt"))

    def stream(self, input_data: ProjectRequirements) -> Generator[str, None, BOM]:
        return (yield from self.llm.stream_structured(self._prompt(input_data), BOM, get_prompt("system.txt")))
