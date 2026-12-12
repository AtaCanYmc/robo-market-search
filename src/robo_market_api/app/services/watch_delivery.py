"""Outbound delivery for the watchlist configured by the API operator."""

from dataclasses import dataclass
import hashlib
import hmac
from http.client import HTTPSConnection
import json
import sqlite3
from urllib.parse import urlsplit

from robo_market_api.app.core.config import Settings


@dataclass(frozen=True)
class WatchDelivery:
    owner: str
    webhook_url: str = ""
    webhook_secret: str = ""
    telegram_token: str = ""
    telegram_chat: str = ""

    @classmethod
    def from_settings(cls, settings: Settings) -> "WatchDelivery | None":
        key = settings.ROBO_WATCH_DELIVERY_KEY
        if key is None:
            return None
        secret = settings.ROBO_WATCH_WEBHOOK_SECRET
        token = settings.ROBO_WATCH_TELEGRAM_TOKEN
        webhook = str(settings.ROBO_WATCH_WEBHOOK_URL or "")
        chat = settings.ROBO_WATCH_TELEGRAM_CHAT_ID or ""
        if bool(webhook) != bool(secret) or bool(chat) != bool(token):
            raise ValueError("Configure both values for each watch delivery channel")
        if webhook:
            url = urlsplit(webhook)
            if url.scheme != "https" or url.username is not None or url.fragment:
                raise ValueError("Watch delivery webhook requires an HTTPS URL without credentials or fragment")
        telegram_token = token.get_secret_value() if token else ""
        if telegram_token and (
            not chat.removeprefix("-").isdigit()
            or not telegram_token.replace(":", "").replace("_", "").replace("-", "").isalnum()
        ):
            raise ValueError("Invalid watch delivery Telegram token or chat ID")
        return cls(key.hex, webhook, secret.get_secret_value() if secret else "", telegram_token, chat)

    @property
    def channels(self) -> tuple[str, ...]:
        return tuple(
            channel for channel, configured in (("webhook", self.webhook_url), ("telegram", self.telegram_token)) if configured
        )

    def send(self, event: sqlite3.Row) -> None:
        payload = {
            field: event[field] for field in ("notification_id", "offer_id", "title", "url", "kind", "price", "observed_at")
        }
        if event["channel"] == "webhook":
            body = json.dumps(payload, ensure_ascii=False).encode()
            signature = hmac.new(self.webhook_secret.encode(), body, hashlib.sha256).hexdigest()
            post_json(
                self.webhook_url,
                body,
                {
                    "X-Watch-Signature": f"sha256={signature}",
                    "Idempotency-Key": f"watch-{event['notification_id']}",
                },
            )
        else:
            title = event["title"]
            change = "Hedef fiyata ulaştı" if event["kind"] == "target_price" else "Yeniden stokta"
            price = f" ({event['price']:.2f} TL)" if event["price"] is not None else ""
            body = json.dumps(
                {
                    "chat_id": self.telegram_chat,
                    "text": f"{change}{price} • {title}\n{event['url']}"[:4000],
                    "link_preview_options": {"is_disabled": True},
                },
                ensure_ascii=False,
            ).encode()
            post_json(f"https://api.telegram.org/bot{self.telegram_token}/sendMessage", body, {})


def post_json(url: str, body: bytes, headers: dict[str, str]) -> None:
    parts = urlsplit(url)
    connection = HTTPSConnection(parts.hostname or "", parts.port, timeout=10)
    path = parts.path or "/"
    if parts.query:
        path += f"?{parts.query}"
    try:
        connection.request("POST", path, body, {"Content-Type": "application/json", **headers})
        status = connection.getresponse().status
        if not 200 <= status < 300:
            raise OSError(f"Notification destination returned HTTP {status}")
    finally:
        connection.close()
