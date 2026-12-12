# Contributing to Robo Market Search

Use the issue templates for bugs and feature proposals. Submit code and documentation changes as pull requests against `main`.

---

## Table of Contents

1. [Code of Conduct](#code-of-conduct)
2. [How Can I Contribute?](#how-can-i-contribute)
   - [Reporting Bugs](#reporting-bugs)
   - [Suggesting Features](#suggesting-features)
   - [Submitting a Pull Request](#submitting-a-pull-request)
3. [Development Setup](#development-setup)
4. [Commit Message Convention](#commit-message-convention)
5. [Code Style](#code-style)
6. [Project Structure](#project-structure)
7. [Release Process](#release-process)

---

## Code of Conduct

This project adheres to the [Contributor Covenant](https://www.contributor-covenant.org/)
code of conduct. By participating, you are expected to uphold this standard.
Please report unacceptable behaviour to **atacanymc@gmail.com**.

---

## How Can I Contribute?

### Reporting Bugs

Before filing a bug report, please search the [existing issues](https://github.com/AtaCanYmc/robo-market-search/issues)
to avoid duplicates.

When you do file a bug, use the **Bug Report** issue template and include:

- Your Python version and OS.
- The exact version of `robo-market-search` (`pip show robo-market-search`).
- A **minimal reproducible example** that triggers the bug.
- Full stack trace / error output.

> [!IMPORTANT]
> For security-related vulnerabilities, please follow our [Security Policy](SECURITY.md)
> and **do not** open a public issue.

### Suggesting Features

Use the **Feature Request** issue template. Describe the problem you want to
solve and why the current behaviour is insufficient. Include mockups, API
designs, or code sketches if you have them.

### Submitting a Pull Request

1. **Fork** the repository and create a branch from `main`:
   ```bash
   git checkout -b codex/update-provider
   ```
2. Make your changes (see [Development Setup](#development-setup) below).
3. Run `make check` followed by `make test`.
4. Write or update tests where applicable.
5. Commit using [Conventional Commits](#commit-message-convention).
6. Push to your fork and open a **Pull Request** against `main`.
7. Fill in the PR template completely.

Include the commands you ran and any checks you could not run in the PR description.

---

## Development Setup

### Prerequisites

- Python 3.10+; Python 3.11 for the local pre-commit hooks
- `git`

### Clone and install in editable mode

```bash
# 1. Clone your fork
git clone https://github.com/AtaCanYmc/robo-market-search.git
cd robo-market-search

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate

# 3. Setup development environment & install git hooks
make setup

# Or manually:
# pip install -e ".[all,dev]"
# pre-commit install
# pre-commit install --hook-type commit-msg
```

> [!TIP]
> Run `make help` at any time to see all available development, testing, and service commands.

### Running the linter & formatter

```bash
# Run all code quality checks (formatting check, lint, typecheck)
make check

# Automatically format code and fix lint issues
make fix

# Or individual targets:
make lint          # Check code with Ruff
make lint-fix      # Fix auto-fixable lint issues
make format        # Format files with Ruff
make pre-commit    # Run all pre-commit hooks manually
```

### Type checking

```bash
make typecheck
# Or: pre-commit run mypy --all-files
```

### Running tests

```bash
# Run all unit tests
make test
# Or: pytest

# Run tests with verbose output
make test-v

# Run tests with coverage report
make test-cov
```

Python tests use mocks and run offline. Live Bruno API checks and scheduled store health checks are separate from pytest.

---

## Commit Message Convention

This project uses **[Conventional Commits](https://www.conventionalcommits.org/)**
to drive automated versioning and changelog generation via
[release-please](https://github.com/googleapis/release-please).

### Format

```
<type>(<scope>): <short summary>

[optional body]

[optional footer(s)]
```

### Types

| Type       | Version bump | When to use                                            |
| ---------- | ------------ | ------------------------------------------------------ |
| `feat`     | minor        | A new feature visible to end users                     |
| `fix`      | patch        | A bug fix                                              |
| `perf`     | patch        | A performance improvement                              |
| `refactor` | -            | Code change that is neither a feature nor a bug fix    |
| `docs`     | -            | Documentation only                                     |
| `test`     | -            | Adding or updating tests                               |
| `build`    | -            | Build system or dependency changes                     |
| `ci`       | -            | CI/CD configuration changes                            |
| `chore`    | -            | Other changes that don't affect the package itself     |
| `revert`   | patch        | Reverts a previous commit                              |

### Breaking changes

Append `!` after the type/scope **or** add a `BREAKING CHANGE:` footer to
trigger a **major** version bump:

```
feat(api)!: rename an endpoint

BREAKING CHANGE: clients must use the renamed endpoint
```

### Examples

```
feat(cli): add --json output flag
fix(robotistan): handle empty search result gracefully
docs: update MCP configuration example for Claude Desktop
chore(deps): bump curl_cffi from 0.5.10 to 0.6.0
```

---

## Code Style

This project uses **[Ruff](https://docs.astral.sh/ruff/)** for both linting and formatting, and **[Mypy](https://mypy.readthedocs.io/)** for static type checking. All settings live in `pyproject.toml`.

- Maximum line length: **127 characters**
- Quote style: **double quotes**
- Import order: `stdlib → third-party → first-party` (enforced by ruff/isort)
- Type hints: **required** in core `shared/`, `unified/` and `robo_market_service` modules; encouraged everywhere
- Docstrings: **Google style**

CI runs pre-commit against all tracked files, tests Python 3.10–3.12, and tests and builds the React frontend. See the [CI and release guide](docs/ci.md) for local commands and GitHub settings.

---

## Project Structure

```
src/
├── robo_market_search/   # Core scraping & unified search library
│   ├── providers/        # BaseStore and registry
│   ├── robotistan/       # Robotistan client
│   ├── robolink/         # Robolink client
│   ├── robo90/           # Robo90 client
│   ├── direncnet/        # Direnç.net client
│   ├── ozdisan/          # Özdisan client
│   ├── motorobit/        # Motorobit client
│   ├── unified/          # UnifiedSearchClient
│   ├── cli/              # robo-search CLI
│   ├── mcp/              # MCP server (robo-mcp)
│   └── bot/              # Telegram bot (robo-bot)
├── robo_market_service/  # Search caching, synonyms, retries & deduplication
├── robo_market_agent/    # AI BOM generation, compatibility & BYOK engine
└── robo_market_api/      # FastAPI REST API (robo-api)
app/                      # Desktop & Web Application (Tauri v2 + React)
```

---

## Release Process

Releases are **fully automated** via
[release-please](https://github.com/googleapis/release-please).

1. Commits merged to `main` are analysed for Conventional Commit types.
2. `release-please` opens (or updates) a **Release PR** that bumps the version
   in `pyproject.toml` and updates `CHANGELOG.md`.
3. When that PR is merged, a GitHub Release and tag are created automatically.
4. The `release-please.yml` workflow then builds and publishes the new version
   to [PyPI](https://pypi.org/project/robo-market-search/) via Trusted
   Publishing (OIDC). The standalone CLI and Tauri builds run in parallel and
   attach their artifacts to the same GitHub Release.

**As a contributor, you do not need to worry about version numbers.** Just use
Conventional Commits and the tooling takes care of the rest.

<!-- explanatory-diagram:start -->

## Explanatory diagram

Frontend changes additionally run npm test and npm run build; version files are managed by Release Please.

![Contribution verification](docs/diagrams/contributing.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Prepare a branch<br/>main -&gt; codex/&lt;change&gt;"]
    N1["Change and verify<br/>make check + make test"]
    N0 -->|"IMPLEMENT"| N1
    N2["Open a pull request<br/>Conventional Commits + check results"]
    N1 -->|"REVIEW"| N2
    N3["Release Please<br/>version PR -&gt; tag + packages"]
    N2 -->|"MERGE"| N3
```

</details>

[Standalone HTML diagram](docs/diagrams/contributing.html)
<!-- explanatory-diagram:end -->
