# Development Guide

This document covers local development, testing, code formatting, and release workflows for contributors.

---

## Repository Layout

```text
src/
├── robo_market_search/    # six clients, providers, shared, search, unified, cart, cli, mcp, bot
├── robo_market_service/   # cache, synonyms, ranking, component alternatives
├── robo_market_agent/     # providers, models, prompts, pipeline
└── robo_market_api/       # FastAPI routes, settings, services and models
app/
├── frontend/             # React/Vite and src-tauri
└── backend/              # Python launcher and Docker wrapper
tests/                    # offline Python tests
bruno/                    # requests against a running API
scripts/                  # build and maintenance utilities
website/                  # static project site
docs/                     # guides, ADRs and diagrams
```

---

## Quick Start with Makefile

A [`Makefile`](../Makefile) automates common development workflows. If `.venv/bin/python` exists, `make` targets automatically detect and use virtual environment binaries.

Run `make help` to inspect all available targets:

```bash
make help
```

### Makefile Command Reference

| Command | Description | Equivalent Underlying Command |
| :--- | :--- | :--- |
| `make setup` | Full dev setup (install all extras, dev tools & git hooks) | `pip install -e ".[all,dev]" && pre-commit install ...` |
| `make install` | Editable install of core package | `pip install -e .` |
| `make install-all` | Editable install with all optional features | `pip install -e ".[all]"` |
| `make install-dev` | Editable install with all features + dev tools | `pip install -e ".[all,dev]"` |
| `make test` | Run pytest test suite | `pytest` |
| `make test-v` | Verbose pytest execution with short tracebacks | `pytest -v --tb=short` |
| `make test-cov` | Pytest with cross-package coverage report | `pytest --cov=... --cov-report=term-missing tests/` |
| `make test-api` | Run the Bruno API collection against a running API | `cd bruno && bru run --env local` |
| `make test-api-docker` | Same, using the `docker` environment | `cd bruno && bru run --env docker` |
| `make lint` | Check code with Ruff | `ruff check src tests app scripts` |
| `make lint-fix` | Auto-fix lint violations with Ruff | `ruff check --fix src tests app scripts` |
| `make format` | Format code using Ruff | `ruff format src tests app scripts` |
| `make format-check` | Verify formatting without modifying files | `ruff format --check src tests app scripts` |
| `make typecheck` | Run static type checking via Mypy hook | `pre-commit run mypy --all-files` |
| `make pre-commit` | Run all pre-commit hooks on all files | `pre-commit run --all-files` |
| `make check` | Run format-check, lint, and typecheck | Runs formatting check, lint & typecheck |
| `make fix` | Apply code formatting and auto-fixes | Runs `format` and `lint-fix` |
| `make run-api` | Launch FastAPI REST API with auto-reload (port 8000) | `uvicorn robo_market_api.app.main:app --reload` |
| `make run-agent` | Launch interactive AI hardware agent CLI | `python -m robo_market_agent.cli` |
| `make run-mcp` | Launch Model Context Protocol server | `python -m robo_market_search.mcp.server` |
| `make run-bot` | Launch Telegram bot | `python -m robo_market_search.bot.server` |
| `make run-cli` | Display CLI help menu | `python -m robo_market_search.cli.main --help` |
| `make docker-build` | Build API Docker image | `docker build -t robo-market-api .` |
| `make docker-up` | Start API container via Docker Compose | `docker compose up -d` |
| `make docker-down` | Stop API container via Docker Compose | `docker compose down` |
| `make app-up` | Start full application stack (Frontend + Backend) | `docker compose -f app/docker-compose.yml up -d` |
| `make app-down` | Stop full application stack | `docker compose -f app/docker-compose.yml down` |
| `make build` | Build wheel and sdist packages | `uv build` when available, otherwise `python -m build` |
| `make clean` | Remove build artifacts, caches, and `.pyc` files | Cleans `build/`, `dist/`, `__pycache__`, `.pytest_cache/` |

---

## Running Tests & Quality Checks

### 1. Pytest Test Suite

Create a Python 3.10+ virtual environment, activate it and run `make setup`. The pre-commit Python hooks require Python 3.11 locally. `make setup` installs `.[all,dev]` and pre-commit plus commit-message hooks. Python tests are mock-based and run offline. Bruno tests are separate and need a running API plus network access for store calls.

```bash
# Run all unit tests
make test
# Or: pytest

# Run tests with verbose output
make test-v
# Or: pytest -v --tb=short

# Run tests with coverage report
make test-cov
# Or: pytest --cov=src --cov-report=term-missing tests/
```

---

### 2. Linting & Formatting (`Ruff` & `MyPy`)

We enforce strict code formatting using **Ruff** and type checking via **MyPy**:

```bash
# Check formatting and lint
make check

# Automatically format code and fix lint issues
make fix

# Or execute specific targets:
make lint          # Ruff lint check
make lint-fix      # Ruff lint auto-fix
make format        # Ruff format
make format-check  # Ruff format check
make typecheck     # Mypy static type check
```

---

### 3. Pre-commit Hooks

Ensure pre-commit hooks are installed locally before committing code:

```bash
# Install git hooks
make setup
# Or: pre-commit install && pre-commit install --hook-type commit-msg

# Run all pre-commit hooks manually
make pre-commit
# Or: pre-commit run --all-files
```

---

## Local Service Execution

You can quickly spin up individual services for local testing:

```bash
# Start FastAPI REST API server (http://localhost:8000)
make run-api

# Start AI Hardware Agent CLI
make run-agent

# Start MCP Server
make run-mcp

# Launch Application Stack (React + FastAPI) in Docker
make app-up
make app-down
```

---

## Release Process (`release-please`)

Releases are fully automated via GitHub Actions using **Google Release Please**:

1. Merge PRs with [Conventional Commits](https://www.conventionalcommits.org/) (`feat: ...`, `fix: ...`, `docs: ...`).
2. Release Please automatically creates/updates a Release PR with `CHANGELOG.md` updates.
3. When the Release PR is merged, GitHub Actions builds and publishes wheels to PyPI and GitHub Releases.

## Frontend BOM ve sepet CSV testleri

Node.js 22.18 veya üzeriyle depo kökünden çalıştırın.

```bash
cd app/frontend
npm ci
npm test
npm run build
```

`npm test`, BOM ayrıştırmayı ve tek mağazalı ya da bölünmüş sepetin CSV çıktısını denetler. CSV testleri alternatif kodunu, aynı parçayı içeren ayrı BOM satırlarını, kargo toplamlarını ve özel karakterleri kapsar. Proje testleri sürüm kaydetme ve yeniden açmayı, tekrarlı satır farklarını ve depolama hatalarını denetler. Envanter testleri eldeki stoğun satırlar arasında paylaştırılmasını, eksik adetlerin CSV’ye aktarılmasını ve envanterin hesaplama sırasında değişmemesini kapsar. Teslimat testleri kısmi teslimatları, kalan adedi aşan ve tekrarlanan paketleri, eşzamanlı onayı, eski tamamlanmış siparişleri ve yazma hatasında envanterin korunmasını kapsar. İptal ve iade testleri bekleyen adet, iade edilebilir adet, mevcut stok ve işlem referansı kontrollerini doğrular. Hareket geçmişi testleri önceki ve yeni adetleri, referansları, eski kayıt uyumluluğunu ve başarısız yazmanın iz bırakmamasını denetler. Hareket CSV testleri parça filtresini, tarih sınırlarını, geçersiz aralıkları ve sayfalamadan bağımsız çıktıyı doğrular.

## Terminal demo kayıtları

[VHS kayıt rehberi](demos/README.md), ortak terminal ayarlarını ve sürüm/yardım, canlı arama, sepet ve ajan için ayrı `.tape` dosyalarını içerir. Sözdizimi kontrolü ağ gerektirmez; canlı senaryolar mağaza yanıtlarına bağlıdır.

<!-- explanatory-diagram:start -->

## Explanatory diagram

Python tests run offline. Bruno requests need a running API and can contact real stores.

![Local verification workflow](diagrams/development.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Set up the checkout<br/>Python environment + make setup"]
    N1["Implement the change<br/>src / tests / app / scripts"]
    N0 -->|"EDIT"| N1
    N2["Python verification<br/>make check then make test"]
    N1 -->|"CHECK"| N2
    N3["Frontend verification when relevant<br/>npm test + npm run build"]
    N2 -->|"VERIFY UI"| N3
```

</details>

[Standalone HTML diagram](diagrams/development.html)
<!-- explanatory-diagram:end -->
