"""Tests for robo-agent CLI OS credential store and legacy plaintext config migration."""

import json
import stat

from robo_market_agent import cli
from robo_market_agent.credentials import FileFallbackCredentialStore, migrate_legacy_config


class _MemoryCredentialStore:
    backend_name = "memory-test"
    is_plaintext_fallback = False

    def __init__(self):
        self.secrets: dict[str, str] = {}

    def get_secret(self, key: str):
        return self.secrets.get(key)

    def set_secret(self, key: str, value: str) -> None:
        self.secrets[key] = value

    def delete_secret(self, key: str) -> None:
        self.secrets.pop(key, None)


def test_migrate_legacy_plaintext_config_moves_keys_to_store(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(
        json.dumps(
            {
                "openai_api_key": "sk-legacy-secret-1234",
                "anthropic_api_key": "sk-ant-legacy-9999",
                "default_provider": "openai",
                "openai_model": "gpt-4o",
            }
        ),
        encoding="utf-8",
    )
    store = _MemoryCredentialStore()

    migrated = migrate_legacy_config(cfg, store)
    assert set(migrated) == {"openai_api_key", "anthropic_api_key"}
    assert store.get_secret("openai_api_key") == "sk-legacy-secret-1234"
    assert store.get_secret("anthropic_api_key") == "sk-ant-legacy-9999"

    sanitized = json.loads(cfg.read_text(encoding="utf-8"))
    assert "openai_api_key" not in sanitized
    assert "anthropic_api_key" not in sanitized
    assert sanitized == {"default_provider": "openai", "openai_model": "gpt-4o"}


def test_cli_config_set_clear_and_env_precedence(tmp_path, monkeypatch):
    store = _MemoryCredentialStore()
    monkeypatch.setattr(cli, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cli, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(cli, "_get_credential_store", lambda: store)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    cli.config_set(provider="openai", api_key="sk-stored-987654321", base_url=None, model="gpt-4o-mini", default=True)

    # Secret must live in credential store, never in plaintext config.json
    assert store.get_secret("openai_api_key") == "sk-stored-987654321"
    saved_json = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert "openai_api_key" not in saved_json
    assert saved_json["openai_model"] == "gpt-4o-mini"
    assert cli._get_api_key("openai", "") == "sk-stored-987654321"

    # Environment variable takes precedence over stored credential
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env-override")
    assert cli._get_api_key("openai", "") == "sk-env-override"
    monkeypatch.delenv("OPENAI_API_KEY")

    # config_clear removes both store secrets and config.json
    cli.config_clear()
    assert store.get_secret("openai_api_key") is None
    assert not (tmp_path / "config.json").exists()


def test_file_fallback_credential_store_uses_0600_permissions(tmp_path):
    creds_file = tmp_path / "credentials.json"
    store = FileFallbackCredentialStore(creds_file)
    store.set_secret("groq_api_key", "gsk_test_123456")

    assert store.get_secret("groq_api_key") == "gsk_test_123456"
    mode = stat.S_IMODE(creds_file.stat().st_mode)
    assert mode == 0o600

    store.delete_secret("groq_api_key")
    assert store.get_secret("groq_api_key") is None
    assert not creds_file.exists()


def test_secret_redaction_and_linux_secret_tool_backend(monkeypatch):
    import logging
    from types import SimpleNamespace

    from robo_market_agent.credentials import LinuxSecretToolStore, SecretRedactingFilter, redact_secrets

    secret = "sk-live-super-secret-token-999"
    assert "[REDACTED]" in redact_secrets(f"Request failed with {secret}", [secret])
    assert secret not in redact_secrets(f"Request failed with {secret}", [secret])

    filt = SecretRedactingFilter([secret])
    record = logging.LogRecord("test", logging.ERROR, "cli.py", 1, "Auth failed: %s", (secret,), None)
    assert filt.filter(record) is True
    assert secret not in record.getMessage()

    calls = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs.get("input")))
        if "lookup" in cmd:
            return SimpleNamespace(returncode=0, stdout=f"{secret}\n")
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr("robo_market_agent.credentials.subprocess.run", fake_run)
    linux_store = LinuxSecretToolStore()
    linux_store.set_secret("openai_api_key", secret)
    assert linux_store.get_secret("openai_api_key") == secret
    linux_store.delete_secret("openai_api_key")
    assert len(calls) == 3
