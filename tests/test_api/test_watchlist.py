from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from robo_market_api.app.api.v1.watchlist import get_watchlist
from robo_market_api.app.core.config import settings
from robo_market_api.app.main import create_app
from robo_market_api.app.models.watchlist import WatchRequest
from robo_market_api.app.services import watchlist as tracking
from robo_market_api.app.services.watchlist import Watchlist
from robo_market_search.shared.models import Product

OFFER = {
    "store": "robotistan",
    "url": "https://www.robotistan.com/esp32",
    "title": "ESP32",
    "query": "esp32",
    "target_price": 100,
}


@pytest.fixture
def watchlist(tmp_path):
    return Watchlist(tmp_path / "watchlist.db", 60)


def test_watchlist_persists_history_detects_transitions_and_rearms(watchlist):
    offer = watchlist.save("owner", WatchRequest(**OFFER))
    assert watchlist.save("owner", WatchRequest(**{**OFFER, "url": "http://robotistan.com/esp32/#top"})) == offer

    watchlist.record(offer, 1, 95, True)
    assert watchlist.notifications("owner") == []
    watchlist.record(offer, 2, 110, False)
    watchlist.record(offer, 3, None, None)
    assert watchlist.offers("owner")[0].observed_at == 2
    watchlist.record(offer, 4, float("nan"), None)
    watchlist.record(offer, 5, 100, True)
    watchlist.record(offer, 6, 90, True)
    watchlist.record(offer, 7, 90, True)
    watchlist.record(offer, 4, 120, False)  # Late result.
    assert {alert.kind for alert in watchlist.notifications("owner")} == {"target_price", "restock"}
    assert len(watchlist.notifications("owner")) == 2

    watchlist.record(offer, 8, 101, False)
    watchlist.record(offer, 9, 99, True)
    reopened = Watchlist(watchlist.path, 60)
    alerts = reopened.notifications("owner")
    assert len(alerts) == 4
    assert sum(alert.kind == "restock" for alert in alerts) == 2
    assert [row.observed_at for row in reopened.history("owner", offer)] == [9, 8, 6, 5, 2, 1]
    assert reopened.mark_read("owner", alerts[0].id)
    assert reopened.notifications("owner")[0].is_read is True


def test_target_edit_and_disabled_price_alert(watchlist):
    offer = watchlist.save("owner", WatchRequest(**OFFER))
    watchlist.record(offer, 1, 110, True)
    assert watchlist.set_target("owner", offer, 120)
    watchlist.record(offer, 2, 105, True)
    assert watchlist.notifications("owner") == []
    assert watchlist.set_target("owner", offer, None)
    watchlist.record(offer, 3, 99, True)
    assert watchlist.notifications("owner") == []


def test_checks_match_exact_offer_and_ignore_unknown_stock(monkeypatch, watchlist):
    offer = watchlist.save("owner", WatchRequest(**OFFER))
    samples = [
        Product("Other", 99, "TL", "https://www.robotistan.com/other", "Robotistan"),
        Product("ESP32", 110, "TL", OFFER["url"], "Robotistan", in_stock=False),
    ]
    searches = []

    class Provider:
        def search(self, query, limit):
            searches.append((query, limit))
            return samples

    clock = 60
    monkeypatch.setattr(tracking.time, "time", lambda: clock)
    monkeypatch.setattr(tracking.default_registry, "get", lambda store: Provider)
    watchlist.check_due()

    clock += 60
    samples.pop()
    watchlist.check_due()
    assert watchlist.offers("owner")[0].in_stock is False
    assert watchlist.notifications("owner") == []

    clock += 60
    samples.append(Product("ESP32", 50, "USD", OFFER["url"], "Robotistan", stock_confirmed=False))
    watchlist.check_due()
    assert watchlist.notifications("owner") == []
    assert watchlist.offers("owner")[0].price == 110

    clock += 60
    samples[-1] = Product("ESP32", 100, "TL", OFFER["url"], "Robotistan")
    watchlist.check_due()
    assert len(searches) == 4
    assert len(watchlist.notifications("owner")) == 2
    assert watchlist.offers("owner")[0].in_stock is True
    assert watchlist.history("owner", offer)[0].price == 100


def test_concurrent_claims_and_observations_do_not_duplicate_alerts(watchlist):
    offer = watchlist.save("owner", WatchRequest(**OFFER))
    watchlist.record(offer, 1, 110, False)

    with ThreadPoolExecutor(max_workers=4) as pool:
        claims = list(pool.map(watchlist.claim_due, [10] * 8))
        list(pool.map(lambda stamp: watchlist.record(offer, stamp, 100, True), range(11, 19)))
    assert sum(claim is not None for claim in claims) == 1
    assert len(watchlist.notifications("owner")) == 2
    assert len(watchlist.history("owner", offer)) == 2


def test_api_watchlists_and_notifications_are_isolated(watchlist, monkeypatch):
    monkeypatch.setattr(settings, "ROBO_WATCH_DB_PATH", watchlist.path.with_name("runtime.db"))
    app = create_app()
    app.dependency_overrides[get_watchlist] = lambda: watchlist
    first = {"X-Watch-Key": str(uuid4())}
    second = {"X-Watch-Key": str(uuid4())}

    with TestClient(app) as client:
        response = client.post("/api/v1/watchlist/offers", json=OFFER, headers=first)
        assert response.status_code == 201
        offer = response.json()["id"]
        assert client.get("/api/v1/watchlist/offers", headers=second).json() == []
        assert client.get(f"/api/v1/watchlist/offers/{offer}/history", headers=second).status_code == 404
        assert (
            client.patch(f"/api/v1/watchlist/offers/{offer}", json={"target_price": None}, headers=second).status_code == 404
        )
        assert (
            client.post("/api/v1/watchlist/offers", json={**OFFER, "url": "https://127.0.0.1/x"}, headers=first).status_code
            == 422
        )

        watchlist.record(offer, 1, 110, False)
        watchlist.record(offer, 2, 100, True)
        assert client.get(f"/api/v1/watchlist/offers/{offer}/history", headers=first).json()[0]["in_stock"] is True
        alerts = client.get("/api/v1/watchlist/notifications", headers=first).json()
        assert len(alerts) == 2
        assert client.get("/api/v1/watchlist/notifications", headers=second).json() == []
        notification_path = f"/api/v1/watchlist/notifications/{alerts[0]['id']}/read"
        assert client.post(notification_path, headers=second).status_code == 404
        assert client.post(notification_path, headers=first).status_code == 204
        assert client.get("/api/v1/watchlist/notifications", headers=first).json()[0]["is_read"] is True
        assert client.delete(f"/api/v1/watchlist/offers/{offer}", headers=first).status_code == 204
        assert client.get("/api/v1/watchlist/notifications", headers=first).json() == []


def test_watchlist_lifespan_initializes_persistent_storage(monkeypatch, tmp_path):
    path = tmp_path / "state" / "watchlist.db"
    monkeypatch.setattr(settings, "ROBO_WATCH_DB_PATH", path)
    monkeypatch.setattr(Watchlist, "check_due", lambda self: None)
    with TestClient(create_app()) as client:
        assert client.get("/api/v1/watchlist/offers", headers={"X-Watch-Key": str(uuid4())}).json() == []
        assert path.exists()


def test_external_delivery_is_owner_scoped_and_retries_only_failed_channel(monkeypatch, tmp_path):
    from robo_market_api.app.services.watch_delivery import WatchDelivery

    delivery = WatchDelivery("owner", "https://hooks.example/alerts", "secret", "telegram-token", "123")
    path = tmp_path / "delivery.db"
    watchlist = Watchlist(path, 60, delivery)
    now = [20]
    monkeypatch.setattr(tracking.time, "time", lambda: now[0])
    calls = []

    def send(self, row):
        calls.append((row["channel"], row["notification_id"], row["kind"]))
        if row["channel"] == "webhook" and row["attempts"] == 0:
            raise TimeoutError("network stalled")

    monkeypatch.setattr(WatchDelivery, "send", send)

    for owner in ("owner", "other"):
        offer_id = watchlist.save(owner, WatchRequest(**OFFER))
        watchlist.record(offer_id, 10, 120, True)
        watchlist.record(offer_id, 20, 100, True)
        watchlist.record(offer_id, 21, 99, True)

    notification_id = watchlist.notifications("owner")[0].id
    assert len(watchlist.notifications("other")) == 1
    watchlist.deliver_due()
    watchlist.deliver_due()
    assert calls == [("telegram", notification_id, "target_price"), ("webhook", notification_id, "target_price")]

    reopened = Watchlist(path, 60, delivery)
    now[0] += 60
    reopened.deliver_due()
    reopened.deliver_due()
    assert calls[2:] == [("webhook", notification_id, "target_price")]


def test_webhook_signature_and_telegram_payload(monkeypatch):
    import hashlib
    import hmac
    import json

    from robo_market_api.app.services import watch_delivery

    calls = []
    monkeypatch.setattr(watch_delivery, "post_json", lambda url, body, headers: calls.append((url, body, headers)))
    delivery = watch_delivery.WatchDelivery("owner", "https://hooks.example/alerts", "secret", "token", "-123")
    event = {
        "notification_id": 7,
        "offer_id": 4,
        "title": "ESP32",
        "url": OFFER["url"],
        "kind": "restock",
        "price": None,
        "observed_at": 10,
    }
    delivery.send({**event, "channel": "webhook"})
    delivery.send({**event, "channel": "telegram"})
    _, body, headers = calls[0]
    assert json.loads(body) == event
    assert headers["Idempotency-Key"] == "watch-7"
    assert headers["X-Watch-Signature"] == "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    destination, body, _ = calls[1]
    assert destination == "https://api.telegram.org/bottoken/sendMessage"
    assert json.loads(body)["chat_id"] == "-123"
    assert "Yeniden stokta" in json.loads(body)["text"]


def test_canonical_offer_and_price_observation_endpoints_support_bom_tr(tmp_path):
    from fastapi.testclient import TestClient

    from robo_market_api.app.main import create_app

    app = create_app()
    watchlist = Watchlist(tmp_path / "canonical.db", 60)
    app.state.watchlist = watchlist
    client = TestClient(app)

    headers = {"X-Watch-Key": "11111111-1111-4111-8111-111111111111"}
    other_headers = {"X-Watch-Key": "22222222-2222-4222-8222-222222222222"}

    created = client.post("/api/v1/watchlist/offers", json=OFFER, headers=headers)
    assert created.status_code == 201
    offer_id = created.json()["id"]

    # Record a browser-captured observation from bomTR
    obs = client.post(
        f"/api/v1/watchlist/offers/{offer_id}/observations",
        json={
            "price": 149.9,
            "currency": "TL",
            "stock_status": "in_stock",
            "observed_at": 1_700_000_000,
            "source": "bom_tr",
            "match_type": "exact",
            "confidence": 0.98,
        },
        headers=headers,
    )
    assert obs.status_code == 201
    body = obs.json()
    assert body["currency"] == "TRY"
    assert body["source"] == "bom_tr"
    assert body["in_stock"] is True
    assert body["confidence"] == 0.98

    # Wrong owner gets 404
    assert client.get(f"/api/v1/watchlist/offers/{offer_id}/observations", headers=other_headers).status_code == 404

    # Historical observations and canonical offer view stay separated
    obs_list = client.get(f"/api/v1/watchlist/offers/{offer_id}/observations", headers=headers).json()
    assert len(obs_list) == 1
    assert obs_list[0]["price"] == 149.9

    canonical = client.get("/api/v1/watchlist/canonical-offers", headers=headers).json()
    assert len(canonical) == 1
    assert canonical[0]["store_id"] == "robotistan"
    assert canonical[0]["price"] == 149.9
    assert canonical[0]["currency"] == "TRY"
    assert canonical[0]["stock_status"] == "in_stock"


def test_background_worker_run_once_executes_delivery_and_check(tmp_path):
    from robo_market_api.app.worker import run_once

    watchlist = Watchlist(tmp_path / "worker.db", 60)
    # Smoke test: runs cleanly with empty watchlist and no network calls
    run_once(watchlist)
