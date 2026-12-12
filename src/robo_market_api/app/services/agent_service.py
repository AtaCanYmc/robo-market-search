"""
API Agent Service wrapping robo_market_agent capabilities with Bring Your Own API Key (BYOK) support.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any, Dict, Optional

from anyio import CapacityLimiter, to_thread
from anyio.lowlevel import RunVar

from robo_market_api.app.core.errors import APIException
from robo_market_api.app.core.logging import logger
from robo_market_service import SearchService

if TYPE_CHECKING:
    from collections.abc import Generator

    from robo_market_agent.models.agent_models import FinalAgentReport

try:
    from robo_market_agent import RoboMarketAgent
    from robo_market_agent.providers import (
        AnthropicProvider,
        BaseLLMProvider,
        DeepSeekProvider,
        GeminiProvider,
        GroqProvider,
        MockLLMProvider,
        OllamaProvider,
        OpenAIProvider,
    )

    AGENT_AVAILABLE = True
except ImportError:
    RoboMarketAgent = None  # type: ignore
    BaseLLMProvider = Any  # type: ignore
    AGENT_AVAILABLE = False


def create_llm_provider(
    provider_name: Optional[str] = None,
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
    base_url: Optional[str] = None,
    temperature: Optional[float] = None,
    organization: Optional[str] = None,
    extra_headers: Optional[Dict[str, str]] = None,
) -> BaseLLMProvider:
    """
    Factory to instantiate LLM provider with custom user API key or system defaults.
    Direct OpenAI format is the default AI connection.
    """
    from robo_market_api.app.core.config import settings

    configured_provider = settings.ROBO_AGENT_PROVIDER.strip().lower()
    provider = (provider_name or configured_provider or "openai").strip().lower()
    agent_key = settings.ROBO_AGENT_KEY if provider == configured_provider else None
    agent_model = settings.ROBO_AGENT_MODEL if provider == configured_provider else None
    agent_url = settings.ROBO_AGENT_BASE_URL if provider == configured_provider else None
    if (
        base_url
        and provider != "mock"
        and base_url
        not in {
            settings.OPENAI_BASE_URL,
            settings.ROBO_AGENT_BASE_URL,
            "https://api.openai.com/v1",
            "https://api.deepseek.com",
        }
    ):
        raise APIException(status_code=400, message="Use a server-configured provider endpoint", error_code="AGENT_BASE_URL")
    effective_api_key = api_key or agent_key or ""
    effective_model = model_name or agent_model

    if provider == "openai":
        return OpenAIProvider(
            api_key=api_key or settings.OPENAI_API_KEY or agent_key or "",
            model_name=model_name or agent_model or settings.OPENAI_MODEL,
            base_url=base_url or settings.OPENAI_BASE_URL or agent_url,
            temperature=temperature,
            organization=organization,
            extra_headers=extra_headers,
        )
    elif provider == "deepseek":
        return DeepSeekProvider(
            api_key=effective_api_key,
            model_name=effective_model or "deepseek-chat",
            base_url=base_url or agent_url or "https://api.deepseek.com",
            temperature=temperature,
        )
    elif provider == "groq":
        return GroqProvider(api_key=effective_api_key, model_name=effective_model or "openai/gpt-oss-120b")
    elif provider == "anthropic":
        return AnthropicProvider(api_key=effective_api_key, model_name=effective_model or "claude-sonnet-5")
    elif provider == "ollama":
        return OllamaProvider(
            host=base_url or agent_url or "http://localhost:11434",
            model_name=effective_model or "llama3.1",
        )
    elif provider == "mock":
        return MockLLMProvider()
    elif provider == "gemini":
        return GeminiProvider(api_key=effective_api_key, model_name=effective_model or "gemini-3.5-flash-lite")
    else:
        # Fallback to direct OpenAI-compatible format for any custom provider
        return OpenAIProvider(
            api_key=api_key or settings.OPENAI_API_KEY or agent_key or "",
            model_name=model_name or agent_model or settings.OPENAI_MODEL,
            base_url=base_url or settings.OPENAI_BASE_URL or agent_url,
            temperature=temperature,
            organization=organization,
            extra_headers=extra_headers,
        )


_agent_workers: RunVar[CapacityLimiter] = RunVar("agent_workers")
AGENT_WORKER_LIMIT = 4


def _run_agent(prompt: str, **provider_options: Any) -> FinalAgentReport:
    llm_provider = create_llm_provider(**provider_options)
    return RoboMarketAgent(llm_provider=llm_provider, search_service=SearchService(use_cache=False)).run(prompt)


async def _run_agent_in_worker(prompt: str, **provider_options: Any) -> FinalAgentReport:
    limiter = _agent_workers.get(None)
    if limiter is None:
        limiter = CapacityLimiter(AGENT_WORKER_LIMIT)
        _agent_workers.set(limiter)
    return await to_thread.run_sync(partial(_run_agent, prompt, **provider_options), limiter=limiter)


class APIAgentService:
    """
    Service layer for AI Agent endpoints supporting Bring Your Own API Key (BYOK)
    and Direct OpenAI-compatible Connection Schema.
    """

    async def analyze_requirements(
        self,
        prompt: str,
        project_type: Optional[str] = None,
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: Optional[float] = None,
        organization: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Analyze hardware project requirements using designated LLM provider and BYOK key / OpenAI format.
        """
        if not AGENT_AVAILABLE or RoboMarketAgent is None:
            raise APIException(
                status_code=501,
                message="RoboMarketAgent module is not available in environment.",
                error_code="NOT_IMPLEMENTED",
            )

        try:
            res = await _run_agent_in_worker(
                prompt,
                provider_name=provider,
                api_key=api_key,
                model_name=model_name,
                base_url=base_url,
                temperature=temperature,
                organization=organization,
                extra_headers=extra_headers,
            )
            return {
                "provider": provider or "openai",
                "byok_active": bool(api_key),
                "requirements": res.project_requirements.model_dump()
                if hasattr(res.project_requirements, "model_dump")
                else str(res.project_requirements),
                "bom": res.bom.model_dump() if hasattr(res.bom, "model_dump") else str(res.bom),
                "compatibility": res.compatibility_report.model_dump()
                if hasattr(res.compatibility_report, "model_dump")
                else str(res.compatibility_report),
                "optimization": res.optimization_result.model_dump()
                if hasattr(res.optimization_result, "model_dump")
                else str(res.optimization_result),
                "report_summary": res.summary_markdown,
            }
        except APIException:
            raise
        except Exception as exc:
            logger.error("Agent analysis failed (%s)", type(exc).__name__)
            # If execution failed due to provider auth or key missing
            raise APIException(
                status_code=400 if "API key" in str(exc) or "auth" in str(exc).lower() else 500,
                message="Agent analysis failed. Please check your LLM provider configuration.",
                error_code="AGENT_EXECUTION_ERROR",
            )

    async def generate_bom(
        self,
        prompt: str,
        budget: Optional[float] = None,
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: Optional[float] = None,
        organization: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Generate Bill of Materials (BOM) for hardware requirements using BYOK and OpenAI format.
        """
        if not AGENT_AVAILABLE or RoboMarketAgent is None:
            raise APIException(
                status_code=501,
                message="RoboMarketAgent module is not available in environment.",
                error_code="NOT_IMPLEMENTED",
            )

        try:
            res = await _run_agent_in_worker(
                prompt,
                provider_name=provider,
                api_key=api_key,
                model_name=model_name,
                base_url=base_url,
                temperature=temperature,
                organization=organization,
                extra_headers=extra_headers,
            )
            bom_data = res.bom.model_dump() if hasattr(res.bom, "model_dump") else []
            return {
                "provider": provider or "openai",
                "byok_active": bool(api_key),
                "bom": bom_data,
                "budget": budget,
            }
        except APIException:
            raise
        except Exception as exc:
            logger.error("BOM generation failed (%s)", type(exc).__name__)
            raise APIException(
                status_code=500,
                message="BOM generation failed. Please check your LLM provider configuration.",
                error_code="AGENT_EXECUTION_ERROR",
            )

    def stream_bom(
        self,
        prompt: str,
        budget: Optional[float] = None,
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> Generator[tuple[str, dict[str, Any]], None, None]:
        from robo_market_api.app.core.config import settings

        if not AGENT_AVAILABLE or RoboMarketAgent is None:
            raise APIException(status_code=501, message="RoboMarketAgent is unavailable", error_code="NOT_IMPLEMENTED")

        configured_urls = (settings.OPENAI_BASE_URL, settings.ROBO_AGENT_BASE_URL)
        if base_url and base_url not in configured_urls:
            raise APIException(
                status_code=400, message="Streaming requires a server-configured base URL", error_code="AGENT_BASE_URL"
            )
        if (provider or "").strip().lower() == "ollama" and not base_url:
            base_url = settings.ROBO_AGENT_BASE_URL or "http://localhost:11434"

        def events() -> Generator[tuple[str, dict[str, Any]], None, None]:
            try:
                llm = create_llm_provider(
                    provider_name=provider, api_key=api_key, model_name=model_name, base_url=base_url, temperature=temperature
                )
                agent = RoboMarketAgent(llm_provider=llm, search_service=SearchService(use_cache=False))
                requirements = yield from self._stream_step("requirements", agent.step_understander.stream(prompt))
                bom = yield from self._stream_step("bom", agent.step_bom.stream(requirements))
                compatibility = yield from self._stream_step("compatibility", agent.step_compatibility.stream(bom))
                yield (
                    "result",
                    {
                        "provider": provider or "openai",
                        "byok_active": bool(api_key),
                        "budget": budget,
                        "bom": bom.model_dump(mode="json"),
                        "compatibility": compatibility.model_dump(mode="json"),
                    },
                )
            except Exception as exc:
                logger.warning("BOM stream failed (%s)", type(exc).__name__)
                yield "error", {"code": "AGENT_EXECUTION_ERROR", "message": "BOM generation failed"}

        return events()

    @staticmethod
    def _stream_step(name: str, stream: Generator[str, None, Any]) -> Generator[tuple[str, dict[str, Any]], None, Any]:
        try:
            yield "step", {"step": name, "status": "started"}
            while True:
                try:
                    text = next(stream)
                except StopIteration as completed:
                    yield "step", {"step": name, "status": "completed"}
                    return completed.value
                yield "token", {"step": name, "text": text}
        finally:
            stream.close()
