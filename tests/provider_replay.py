"""Offline transport replay shared by provider parser and SDK contract tests."""

import importlib
import json
from pathlib import Path

from robo_market_search.providers.registry import default_registry

FIXTURES = Path(__file__).parent / "fixtures" / "stores"


class Response:
    status_code = 200

    def __init__(self, text="", data=None):
        self.text = json.dumps(data) if data is not None else text
        self.data = data

    def json(self):
        return self.data if self.data is not None else json.loads(self.text)

    def raise_for_status(self):
        pass


def replay(monkeypatch, key, *, data=None, text=None):
    cls = default_registry.get_by_key(key)
    module = importlib.import_module(cls.__module__)
    if hasattr(cls, "_find_current_token"):
        monkeypatch.setattr(cls, "_find_current_token", lambda self, *args: "fixture")
    if hasattr(cls, "_get_dynamic_token"):
        monkeypatch.setattr(cls, "_get_dynamic_token", lambda self, *args: "fixture")

    def respond(url, *args, **kwargs):
        if key == "ozdisan" and "layout/header" not in url:
            return Response((FIXTURES / "ozdisan-detail.html").read_text())
        if data is not None or text is not None:
            return Response(text or "", data)
        path = FIXTURES / f"{key}.json"
        return Response(path.read_text() if path.exists() else (FIXTURES / f"{key}.html").read_text())

    monkeypatch.setattr(module.requests, "get", respond)
    monkeypatch.setattr(module.requests, "post", respond)
    return cls()
