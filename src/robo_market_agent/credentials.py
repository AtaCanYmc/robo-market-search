"""OS credential store integration and legacy plaintext config migration for robo-agent CLI."""

from __future__ import annotations

from contextlib import suppress
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from typing import TYPE_CHECKING, Optional, Protocol

if TYPE_CHECKING:
    from collections.abc import Iterable

SERVICE_NAME = "robo-market-agent"
KNOWN_PROVIDERS = ("openai", "anthropic", "gemini", "groq", "deepseek", "ollama")


class CredentialStore(Protocol):
    """Abstract secret storage backend for CLI API keys."""

    backend_name: str
    is_plaintext_fallback: bool

    def get_secret(self, key: str) -> Optional[str]: ...

    def set_secret(self, key: str, value: str) -> None: ...

    def delete_secret(self, key: str) -> None: ...


class KeyringCredentialStore:
    """Stores secrets in the OS keyring via the optional ``keyring`` package."""

    backend_name = "os-keyring"
    is_plaintext_fallback = False

    def __init__(self, keyring_module: object) -> None:
        self._keyring = keyring_module

    def get_secret(self, key: str) -> Optional[str]:
        val = self._keyring.get_password(SERVICE_NAME, key)  # type: ignore[attr-defined]
        return str(val) if val else None

    def set_secret(self, key: str, value: str) -> None:
        self._keyring.set_password(SERVICE_NAME, key, value)  # type: ignore[attr-defined]

    def delete_secret(self, key: str) -> None:
        with suppress(Exception):
            self._keyring.delete_password(SERVICE_NAME, key)  # type: ignore[attr-defined]


class MacOSKeychainStore:
    """Stores secrets in macOS Keychain via ``/usr/bin/security`` when ``keyring`` is absent."""

    backend_name = "macos-keychain"
    is_plaintext_fallback = False

    def get_secret(self, key: str) -> Optional[str]:
        proc = subprocess.run(
            ["/usr/bin/security", "find-generic-password", "-s", SERVICE_NAME, "-a", key, "-w"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            return None
        value = proc.stdout.strip()
        return value or None

    def set_secret(self, key: str, value: str) -> None:
        subprocess.run(
            ["/usr/bin/security", "add-generic-password", "-U", "-s", SERVICE_NAME, "-a", key, "-w", value],
            capture_output=True,
            text=True,
            check=True,
        )

    def delete_secret(self, key: str) -> None:
        subprocess.run(
            ["/usr/bin/security", "delete-generic-password", "-s", SERVICE_NAME, "-a", key],
            capture_output=True,
            text=True,
            check=False,
        )


class LinuxSecretToolStore:
    """Stores secrets in Linux Secret Service (libsecret) via ``secret-tool``."""

    backend_name = "linux-secret-tool"
    is_plaintext_fallback = False

    def get_secret(self, key: str) -> Optional[str]:
        proc = subprocess.run(
            ["/usr/bin/secret-tool", "lookup", "service", SERVICE_NAME, "account", key],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            return None
        value = proc.stdout.strip()
        return value or None

    def set_secret(self, key: str, value: str) -> None:
        subprocess.run(
            ["/usr/bin/secret-tool", "store", "--label", f"{SERVICE_NAME}:{key}", "service", SERVICE_NAME, "account", key],
            input=value,
            capture_output=True,
            text=True,
            check=True,
        )

    def delete_secret(self, key: str) -> None:
        subprocess.run(
            ["/usr/bin/secret-tool", "clear", "service", SERVICE_NAME, "account", key],
            capture_output=True,
            text=True,
            check=False,
        )


class FileFallbackCredentialStore:
    """Fallback 0600-permission secret file when no OS keychain is available."""

    backend_name = "file-fallback-0600"
    is_plaintext_fallback = True

    def __init__(self, path: Path) -> None:
        self.path = path

    def _read(self) -> dict[str, str]:
        if not self.path.exists():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _write(self, data: dict[str, str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        with suppress(OSError):
            os.chmod(self.path, 0o600)

    def get_secret(self, key: str) -> Optional[str]:
        return self._read().get(key)

    def set_secret(self, key: str, value: str) -> None:
        data = self._read()
        data[key] = value
        self._write(data)

    def delete_secret(self, key: str) -> None:
        data = self._read()
        if key in data:
            del data[key]
            if data:
                self._write(data)
            elif self.path.exists():
                self.path.unlink()


def default_credential_store(fallback_dir: Path) -> CredentialStore:
    """Select the strongest available OS credential store, falling back to a 0600 file."""
    try:
        import keyring  # type: ignore[import-not-found]

        backend = keyring.get_keyring()
        if "fail" not in type(backend).__module__.lower() and "fail" not in type(backend).__name__.lower():
            return KeyringCredentialStore(keyring)
    except Exception:
        pass

    if sys.platform == "darwin" and Path("/usr/bin/security").exists():
        return MacOSKeychainStore()

    if sys.platform.startswith("linux") and Path("/usr/bin/secret-tool").exists():
        return LinuxSecretToolStore()

    return FileFallbackCredentialStore(fallback_dir / "credentials.json")


def redact_secrets(text: str, secrets: Iterable[str]) -> str:
    """Mask any non-trivial secret substrings (length >= 6) with [REDACTED]."""
    masked = text
    for secret in secrets:
        if secret and len(secret) >= 6:
            masked = masked.replace(secret, "[REDACTED]")
    return masked


class SecretRedactingFilter(logging.Filter):
    """Logging filter that strips registered API keys from log records and tracebacks."""

    def __init__(self, secrets: Iterable[str]) -> None:
        super().__init__()
        self._secrets = tuple(s for s in secrets if s and len(s) >= 6)

    def filter(self, record: logging.LogRecord) -> bool:
        if not self._secrets:
            return True
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg, self._secrets)
        if isinstance(record.args, tuple):
            record.args = tuple(redact_secrets(a, self._secrets) if isinstance(a, str) else a for a in record.args)
        elif isinstance(record.args, dict):
            record.args = {k: redact_secrets(v, self._secrets) if isinstance(v, str) else v for k, v in record.args.items()}
        if record.exc_text:
            record.exc_text = redact_secrets(record.exc_text, self._secrets)
        return True


def migrate_legacy_config(config_path: Path, store: CredentialStore) -> list[str]:
    """Move legacy plaintext ``*_api_key`` fields out of ``config.json`` into ``store``."""
    if not config_path.exists():
        return []
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    if not isinstance(raw, dict):
        return []

    migrated: list[str] = []
    cleaned: dict[str, str] = {}
    for key, value in raw.items():
        if isinstance(key, str) and key.endswith("_api_key"):
            if isinstance(value, str) and value.strip():
                store.set_secret(key, value)
                migrated.append(key)
        elif isinstance(key, str) and isinstance(value, str):
            cleaned[key] = value

    if migrated:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(cleaned, indent=2), encoding="utf-8")
        with suppress(OSError):
            os.chmod(config_path, 0o600)

    return migrated
