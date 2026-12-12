# Telegram bot

The Aiogram bot supports `/start` and `/ara <query>`. It runs long polling and calls `UnifiedSearchClient` in an executor so store searches do not block the bot event loop.

## Install and start

```bash
pip install "robo-market-search[bot]"
```

Create a token with BotFather. Set it in `TELEGRAM_BOT_TOKEN` in the process environment, then run:

```bash
robo-bot
```

Alternatively, pass the token with `robo-bot --token`. The explicit argument takes precedence over the environment. Avoid recording real tokens in committed files or shared shell history.

Send `/ara ESP32` in Telegram. The bot requests up to five results per store and displays up to ten results, trimming long messages. Stop it with Ctrl+C.

## Scope

The bot has no `/search`, `/cart` or webhook handler. `BOT_TOKEN` is not read by this entry point. Outbound watchlist Telegram notifications use the separate `ROBO_WATCH_TELEGRAM_*` server settings; they do not require the polling bot process. [Notification settings](configuration.md#saved-offers-and-notifications)

Store blocking, timeouts and empty results can affect searches. [Troubleshooting](troubleshooting.md)

<!-- explanatory-diagram:start -->

## Explanatory diagram

The bot supports /start and /ara. Watchlist outbound Telegram delivery is a separate server worker feature.

![Telegram polling search](diagrams/telegram.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Start the polling bot<br/>--token or TELEGRAM_BOT_TOKEN"]
    N1["Telegram command<br/>/ara ESP32"]
    N0 -->|"RECEIVE"| N1
    N2["Executor task<br/>UnifiedSearchClient.search"]
    N1 -->|"SEARCH"| N2
    N3["Telegram result message<br/>up to ten displayed products"]
    N2 -->|"REPLY"| N3
```

</details>

[Standalone HTML diagram](diagrams/telegram.html)
<!-- explanatory-diagram:end -->
