import json
import os
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from robo_market_agent import CheckpointError, RoboMarketAgent
from robo_market_agent.checkpoints import open_checkpoint, planning_fingerprint
from robo_market_agent.cli import app
from robo_market_agent.providers import MockLLMProvider
from robo_market_search import Product
from robo_market_service import SearchService, ServiceSearchResult


@pytest.fixture
def agent(monkeypatch):
    service = SearchService(use_cache=False)
    p = Product("fixture board", 20, "TL", "https://www.robotistan.com/fixture", "Robotistan")
    monkeypatch.setattr(service, "search_single", lambda req: ServiceSearchResult(req.query, [p]))
    monkeypatch.setattr(service.unified_client, "search", lambda *args, **kwargs: [p])
    agent = RoboMarketAgent(MockLLMProvider(), service)
    for name in ("understander", "bom", "compatibility", "searcher", "normalizer", "optimizer", "reporter"):
        step = getattr(agent, "step_" + name)
        monkeypatch.setattr(step, "execute", Mock(wraps=step.execute))
    return agent


@pytest.mark.parametrize(
    "failed_stage,completed",
    [
        ("understander", 0),
        ("bom", 1),
        ("compatibility", 2),
        ("searcher", 3),
        ("normalizer", 3),
        ("optimizer", 3),
        ("reporter", 3),
    ],
)
def test_resume_after_each_failure_reuses_only_completed_planning(agent, tmp_path, failed_stage, completed):
    path = tmp_path / "project.checkpoint.json"
    step = getattr(agent, "step_" + failed_stage)
    step.execute.side_effect = RuntimeError("interrupted")
    with pytest.raises(RuntimeError, match="interrupted"):
        agent.run("project", checkpoint_path=path)
    snapshot = json.loads(path.read_text())
    assert sum(snapshot[name] is not None for name in ("requirements", "bom", "compatibility")) == completed
    step.execute.side_effect = None
    for name in ("understander", "bom", "compatibility", "searcher", "normalizer", "optimizer", "reporter"):
        getattr(agent, "step_" + name).execute.reset_mock()
    report = agent.run("project", checkpoint_path=path, resume=True)
    assert report.bom.components
    for index, name in enumerate(("understander", "bom", "compatibility")):
        assert getattr(agent, "step_" + name).execute.call_count == int(index >= completed)
    for name in ("searcher", "normalizer", "optimizer", "reporter"):
        assert getattr(agent, "step_" + name).execute.call_count == 1


def test_new_process_can_resume_and_market_prices_are_refreshed(agent, tmp_path, monkeypatch):
    path = tmp_path / "project.checkpoint.json"
    first = agent.run("project", checkpoint_path=path)
    second = RoboMarketAgent(MockLLMProvider(), agent.search_service)
    for name in ("understander", "bom", "compatibility"):
        monkeypatch.setattr(getattr(second, "step_" + name), "execute", Mock(side_effect=AssertionError("planning replayed")))
    p = Product("fresh fixture", 100, "TL", "https://www.robotistan.com/fixture", "Robotistan")
    monkeypatch.setattr(agent.search_service.unified_client, "search", lambda *args, **kwargs: [p])
    again = second.run("project", checkpoint_path=path, resume=True)
    assert first.bom == again.bom
    assert again.optimization_result.grand_total > first.optimization_result.grand_total
    assert "fixture board" not in path.read_text()
    assert "optimization" not in json.loads(path.read_text())


def test_checkpoint_is_opt_in_and_existing_files_are_not_overwritten(agent, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    agent.run("project")
    assert not list(tmp_path.iterdir())
    path = tmp_path / "project.checkpoint.json"
    agent.run("project", checkpoint_path=path)
    before = path.read_bytes()
    with pytest.raises(CheckpointError, match="already exists"):
        agent.run("project", checkpoint_path=path)
    assert path.read_bytes() == before
    with pytest.raises(CheckpointError, match="requires"):
        agent.run("project", resume=True)


@pytest.mark.parametrize("change", ["project", "provider", "model", "endpoint", "temperature", "prompt", "schema"])
def test_resume_rejects_different_inputs_before_any_llm_call(agent, tmp_path, monkeypatch, change):
    path = tmp_path / "project.checkpoint.json"
    agent.run("project", checkpoint_path=path)
    description = "different project" if change == "project" else "project"
    if change == "provider":

        class OtherProvider(MockLLMProvider):
            pass

        agent.llm_provider = OtherProvider()
    if change in {"model", "endpoint", "temperature"}:
        setattr(
            agent.llm_provider,
            {"model": "model_name", "endpoint": "base_url", "temperature": "temperature"}[change],
            "changed",
        )
    if change == "prompt":
        monkeypatch.setattr("robo_market_agent.checkpoints.get_prompt", lambda name: "changed")
    if change == "schema":
        content = json.loads(path.read_text())
        content["version"] = 2
        path.write_text(json.dumps(content))
    agent.step_understander.execute.reset_mock()
    with pytest.raises(CheckpointError):
        agent.run(description, checkpoint_path=path, resume=True)
    agent.step_understander.execute.assert_not_called()


@pytest.mark.parametrize(
    "content",
    [
        "not-json",
        "{}",
        '{"version":1,"fingerprint":"x","bom":{"project_name":"x"}}',
        '{"version":1,"fingerprint":"x","unknown":1}',
    ],
)
def test_corrupt_checkpoint_is_preserved(agent, tmp_path, content):
    path = tmp_path / "project.checkpoint.json"
    path.write_text(content)
    with pytest.raises(CheckpointError):
        agent.run("project", checkpoint_path=path, resume=True)
    assert path.read_text() == content


def test_failed_atomic_write_preserves_last_completed_stage_and_releases_lock(agent, tmp_path, monkeypatch):
    path = tmp_path / "project.checkpoint.json"
    real_replace = os.replace
    calls = []

    def fail_after_requirements(source, target):
        calls.append(1)
        if len(calls) == 3:
            raise OSError("disk full")
        real_replace(source, target)

    monkeypatch.setattr("robo_market_agent.checkpoints.os.replace", fail_after_requirements)
    with pytest.raises(CheckpointError, match="saved"):
        agent.run("project", checkpoint_path=path)
    assert json.loads(path.read_text())["requirements"] is not None
    assert json.loads(path.read_text())["bom"] is None
    assert not list(tmp_path.glob(".project.checkpoint.json.*"))
    monkeypatch.setattr("robo_market_agent.checkpoints.os.replace", real_replace)
    agent.run("project", checkpoint_path=path, resume=True)


def test_concurrent_runs_cannot_mutate_the_same_checkpoint(agent, tmp_path):
    path = tmp_path / "project.checkpoint.json"
    identity = planning_fingerprint("project", agent.llm_provider)
    with open_checkpoint(path, identity, resume=False), pytest.raises(CheckpointError, match="already in use"):
        agent.run("project", checkpoint_path=path, resume=True)
    agent.run("project", checkpoint_path=path, resume=True)


def test_provider_credentials_are_excluded_and_files_are_private(agent, tmp_path):
    path = tmp_path / "project.checkpoint.json"
    agent.llm_provider.api_key = "checkpoint-test-key-do-not-save"
    agent.llm_provider.base_url = "https://user:private-token@example.invalid/v1"
    agent.run("project", checkpoint_path=path)
    raw = path.read_text()
    for value in ("checkpoint-test-key-do-not-save", "private-token", "example.invalid", "api_key", "base_url"):
        assert value not in raw
    if os.name == "posix":
        assert path.stat().st_mode & 0o777 == 0o600
    agent.llm_provider.api_key = "rotated-key"
    agent.run("project", checkpoint_path=path, resume=True)


def test_cli_forwards_checkpoint_options_and_reports_validation_errors(monkeypatch, tmp_path):
    runner = CliRunner()
    assert runner.invoke(app, ["run", "project", "--resume"]).exit_code == 2
    run = Mock(side_effect=CheckpointError("Checkpoint does not exist"))
    monkeypatch.setattr("robo_market_agent.cli.RoboMarketAgent", lambda **kwargs: SimpleNamespace(run=run))
    monkeypatch.setattr("robo_market_agent.cli._get_provider", lambda *args: MockLLMProvider())
    monkeypatch.setattr("robo_market_agent.cli.SearchService", lambda **kwargs: object())
    path = tmp_path / "missing.checkpoint.json"
    result = runner.invoke(app, ["run", "project", "--provider", "mock", "--checkpoint", str(path), "--resume"])
    assert result.exit_code == 1
    assert "Checkpoint does not exist" in result.output
    run.assert_called_once_with("project", checkpoint_path=path, resume=True)


def test_checkpoint_runs_bypass_preexisting_service_and_unified_caches(tmp_path, monkeypatch):
    from robo_market_search import ShippingInfo, UnifiedSearchClient
    from robo_market_search.providers.base import BaseStore
    from robo_market_search.providers.registry import StoreRegistry
    from robo_market_search.shared.cache import SearchCache
    from robo_market_service.cache import ServiceCache

    price = [20]

    class Fixture(BaseStore):
        name = "Robotistan"
        shipping = ShippingInfo(0, 0)

        def search(self, query, limit=10):
            return [Product(query, price[0], "TL", "https://example.com/" + query, self.name)]

    registry = StoreRegistry()
    registry.register(Fixture)
    service = SearchService(use_cache=False)
    service.use_cache = True
    service.cache = ServiceCache(str(tmp_path / "service.db"))
    service.unified_client = UnifiedSearchClient(use_cache=False, registry=registry)
    service.unified_client.use_cache = True
    service.unified_client.cache = SearchCache(str(tmp_path / "unified.db"))
    monkeypatch.setattr("robo_market_service.search_service.search", lambda query, **kwargs: Fixture().search(query))
    agent = RoboMarketAgent(MockLLMProvider(), service)
    cached_report = agent.run("project")
    path = tmp_path / "run.checkpoint.json"
    agent.run("project", checkpoint_path=path)
    price[0] = 100
    normalize = Mock(wraps=agent.step_normalizer.execute)
    monkeypatch.setattr(agent.step_normalizer, "execute", normalize)
    report = agent.run("project", checkpoint_path=path, resume=True)
    assert all(match.price == 100 for result in normalize.call_args.args[0] for match in result.matches)
    assert report.optimization_result.grand_total == cached_report.optimization_result.grand_total * 5
    assert all(item.unit_price == 100 for group in report.optimization_result.store_groups for item in group.items)
    # The old entries are untouched, demonstrating bypass rather than eviction.
    old = agent.run("project")
    assert old.optimization_result.grand_total == cached_report.optimization_result.grand_total


def test_process_crash_releases_checkpoint_lock(agent, tmp_path):
    import subprocess
    import sys

    path = tmp_path / "crashed.checkpoint.json"
    identity = planning_fingerprint("project", agent.llm_provider)
    script = (
        "from pathlib import Path; import sys; "
        "from robo_market_agent.checkpoints import open_checkpoint; "
        "\nwith open_checkpoint(Path(sys.argv[1]), sys.argv[2], resume=False):\n"
        " print('ready', flush=True)\n sys.stdin.read()\n"
    )
    child = subprocess.Popen(
        [sys.executable, "-c", script, str(path), identity],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert child.stdout.readline().strip() == "ready"
        with pytest.raises(CheckpointError, match="already in use"):
            agent.run("project", checkpoint_path=path, resume=True)
        child.kill()
        child.communicate(timeout=10)
        assert agent.run("project", checkpoint_path=path, resume=True).bom.components
    finally:
        if child.poll() is None:
            child.kill()
        child.communicate(timeout=10)


def test_cli_can_start_and_resume_a_real_offline_pipeline(agent, tmp_path, monkeypatch):
    monkeypatch.setattr("robo_market_agent.cli._load_config", lambda: {})
    monkeypatch.setattr("robo_market_agent.cli._get_provider", lambda *args: agent.llm_provider)
    monkeypatch.setattr("robo_market_agent.cli.SearchService", lambda **kwargs: agent.search_service)
    monkeypatch.setattr("robo_market_agent.cli.RoboMarketAgent", lambda **kwargs: agent)
    path = tmp_path / "cli.checkpoint.json"
    arguments = ["run", "project", "--provider", "mock", "--checkpoint", str(path)]
    runner = CliRunner()
    assert runner.invoke(app, arguments).exit_code == 0
    agent.step_bom.execute.reset_mock()
    assert runner.invoke(app, [*arguments, "--resume"]).exit_code == 0
    agent.step_bom.execute.assert_not_called()


def test_missing_checkpoint_does_not_create_a_directory(agent, tmp_path):
    path = tmp_path / "missing-dir" / "project.checkpoint.json"
    with pytest.raises(CheckpointError, match="does not exist"):
        agent.run("project", checkpoint_path=path, resume=True)
    assert not path.parent.exists()


def test_agent_circuit_rules_are_preserved_and_changed_connections_reject_resume(agent, tmp_path):
    from dataclasses import replace

    from robo_market_service.circuit import CircuitPart, CircuitSpec

    path = tmp_path / "circuit.checkpoint.json"
    circuit = CircuitSpec([CircuitPart("U1", "SN74HC00D", 12)])
    report = agent.run("project", checkpoint_path=path, circuit=circuit)
    assert report.compatibility_report.deterministic.status == "incompatible"
    assert not report.compatibility_report.is_compatible
    assert (
        agent.run("project", checkpoint_path=path, circuit=circuit, resume=True).compatibility_report.deterministic
        == report.compatibility_report.deterministic
    )
    with pytest.raises(CheckpointError, match="differs"):
        agent.run(
            "project",
            checkpoint_path=path,
            circuit=replace(circuit, parts=[replace(circuit.parts[0], supply_v=5)]),
            resume=True,
        )
