"""
Step 1: Project Requirements Extractor Step
"""

from collections.abc import Generator

from robo_market_agent.models.agent_models import ProjectRequirements
from robo_market_agent.pipeline.base import BasePipelineStep
from robo_market_agent.prompts import get_prompt


class ProjectUnderstanderStep(BasePipelineStep[str, ProjectRequirements]):
    """
    Step 1: Understand project description and extract structured ProjectRequirements.
    """

    def _prompt(self, input_data: str) -> str:
        template = get_prompt("understand_project.txt")
        return template.format(user_input=input_data)

    def execute(self, input_data: str) -> ProjectRequirements:
        return self.llm.generate_structured(self._prompt(input_data), ProjectRequirements, get_prompt("system.txt"))

    def stream(self, input_data: str) -> Generator[str, None, ProjectRequirements]:
        return (yield from self.llm.stream_structured(self._prompt(input_data), ProjectRequirements, get_prompt("system.txt")))
