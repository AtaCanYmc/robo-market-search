"""
RoboMarketAgent main orchestrator facade.
Pipeline Execution:
Understand Project -> Extract Requirements -> Generate BOM -> Validate Compatibility
-> Search Components -> Normalize Results -> Optimize Shopping Cart -> Generate Final Report
"""

from pathlib import Path
from typing import Optional

from robo_market_agent.checkpoints import CheckpointError, PlanningCheckpoint, open_checkpoint, planning_fingerprint
from robo_market_agent.models.agent_models import FinalAgentReport
from robo_market_agent.pipeline import (
    BOMGeneratorStep,
    CompatibilityCheckerStep,
    ComponentSearcherStep,
    ProductNormalizerStep,
    ProjectUnderstanderStep,
    ReportGeneratorStep,
    ShoppingOptimizerStep,
)
from robo_market_agent.providers.base import BaseLLMProvider
from robo_market_agent.providers.mock_provider import MockLLMProvider
from robo_market_service.circuit import CircuitSpec
from robo_market_service.search_service import SearchService


class RoboMarketAgent:
    """
    AI Hardware Agent Orchestrator.
    Uses dependency injection for LLM provider and SearchService.
    """

    def __init__(
        self,
        llm_provider: Optional[BaseLLMProvider] = None,
        search_service: Optional[SearchService] = None,
    ):
        self.llm_provider = llm_provider or MockLLMProvider()
        self.search_service = search_service or SearchService()

        # Instantiate pipeline steps
        self.step_understander = ProjectUnderstanderStep(self.llm_provider)
        self.step_bom = BOMGeneratorStep(self.llm_provider)
        self.step_compatibility = CompatibilityCheckerStep(self.llm_provider)
        self.step_searcher = ComponentSearcherStep(self.llm_provider, self.search_service)
        self.step_normalizer = ProductNormalizerStep(self.llm_provider)
        self.step_optimizer = ShoppingOptimizerStep(self.llm_provider, self.search_service)
        self.step_reporter = ReportGeneratorStep(self.llm_provider)

    def run(
        self,
        user_project_description: str,
        *,
        checkpoint_path: Optional[Path] = None,
        resume: bool = False,
        circuit: Optional[CircuitSpec] = None,
    ) -> FinalAgentReport:
        """Run all stages, optionally reusing completed local planning outputs.

        Resume requires the same project, provider/model options, schemas and
        planning prompts. Search, normalization, optimization and reporting always
        run again; no marketplace price or stock is restored from a checkpoint.
        """
        if resume and checkpoint_path is None:
            raise CheckpointError("Resume requires checkpoint_path")
        if checkpoint_path is None:
            return self._run(user_project_description, circuit=circuit)
        fingerprint = planning_fingerprint(user_project_description, self.llm_provider, circuit)
        with open_checkpoint(Path(checkpoint_path), fingerprint, resume=resume) as checkpoint:
            return self._run(user_project_description, checkpoint, circuit=circuit)

    def _run(
        self, description: str, checkpoint: Optional[PlanningCheckpoint] = None, *, circuit: Optional[CircuitSpec] = None
    ) -> FinalAgentReport:
        saved = checkpoint.snapshot if checkpoint else None
        requirements = saved.requirements if saved else None
        if requirements is None:
            requirements = self.step_understander.execute(description)
            if checkpoint:
                checkpoint.snapshot.requirements = requirements
                checkpoint.save()

        bom = saved.bom if saved else None
        if bom is None:
            bom = self.step_bom.execute(requirements)
            if checkpoint:
                checkpoint.snapshot.bom = bom
                checkpoint.save()

        compatibility = saved.compatibility if saved else None
        if compatibility is None:
            compatibility = self.step_compatibility.execute(bom, circuit=circuit)
            if checkpoint:
                checkpoint.snapshot.compatibility = compatibility
                checkpoint.save()

        # Step 4: Search Components Concurrently
        raw_search_results = self.step_searcher.execute(bom, use_cache=checkpoint is None)

        # Step 5: Normalize Product Matches
        normalized_results = self.step_normalizer.execute(raw_search_results)

        # Step 6: Optimize Shopping Cart
        optimization = self.step_optimizer.execute(normalized_results, use_cache=checkpoint is None)

        # Step 7: Generate Final Report
        report = self.step_reporter.execute(
            {
                "requirements": requirements,
                "bom": bom,
                "compatibility": compatibility,
                "optimization": optimization,
            }
        )

        return report
