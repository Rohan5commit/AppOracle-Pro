# AppOracle Pro

**Open-source app market intelligence: ingest public store data, explore earnings heuristics, forecast category trends, and optionally layer Grok AI for build ideas.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.57-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)
[![Contributions welcome](https://img.shields.io/badge/contributions-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Help Wanted](https://img.shields.io/badge/help-wanted-orange.svg)](https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22)

**We are building in the open and looking for contributors.** See [What's next / help wanted](#whats-next--help-wanted) and [CONTRIBUTING.md](CONTRIBUTING.md).

| Links | |
|-------|---|
| **Repository** | https://github.com/seanebones-lang/AppOracle-Pro |
| **Issues** | https://github.com/seanebones-lang/AppOracle-Pro/issues |
| **Good first issues** | https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22 |
| **Help wanted** | https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22 |

---

## Table of Contents

- [Vision](#vision)
- [What's working (v1.0)](#whats-working-v10)
- [Quick start](#quick-start)
- [Architecture](#architecture)
- [What's next / help wanted](#whats-next--help-wanted)
- [How to contribute](#how-to-contribute)
- [Deployment](#deployment)
- [Testing](#testing)
- [Documentation](#documentation)
- [License](#license)

---

## Vision

AppOracle Pro helps indie developers and researchers explore **which app categories and ideas might be worth building**—using **public data** and **transparent heuristics**, not opaque financial claims.

**Pipeline (today):**

1. **Ingest** — Apple iTunes top charts ([`data/providers/apple_charts.py`](data/providers/apple_charts.py))
2. **Store** — SQLite/PostgreSQL via SQLAlchemy ([`data/pipeline.py`](data/pipeline.py))
3. **Estimate** — Revenue heuristics from reviews × category multipliers ([`metrics/estimates.py`](metrics/estimates.py))
4. **Simulate** — NumPy Monte Carlo on stored category history ([`metrics/simulation.py`](metrics/simulation.py))
5. **Narrate (optional)** — Grok for build/marketing text; mock mode without an API key ([`ai_simulations.py`](ai_simulations.py))

**Non-goals for v1:** audited revenue accuracy, proprietary store APIs, or a hosted SaaS product.

---

## What's working (v1.0)

| Area | Status | Notes |
|------|--------|-------|
| **Multi-page dashboards** | Working | Home, Top Apps, Trends, Analytics, Predictions, Settings |
| **Data pipeline** | Working | Apple chart ingest, upserts, scheduler jobs ([`scheduler.py`](scheduler.py)) |
| **Demo dataset** | Working | Settings → Load Demo Data (~30 apps, [`data/seed.py`](data/seed.py)) |
| **Earnings estimates** | Heuristic | Not store-reported revenue ([`metrics/estimates.py`](metrics/estimates.py)) |
| **Category forecasts** | Working | When enough `AppMetric` history exists ([`metrics/simulation.py`](metrics/simulation.py)) |
| **Grok predictions** | Optional | `GROK_API_KEY` + `xai-grok-sdk`; falls back to mock demos |
| **In-app configuration** | Working | Settings → Setup & API Keys → saves to `.env` ([`app/config_manager.py`](app/config_manager.py)) |
| **Docker** | Working | [`Dockerfile`](Dockerfile) — `docker build` / `docker run -p 8501:8501` |
| **Tests** | Working | `pytest` — estimates, ingestion, simulation, pipeline |
| **Google ingest** | Experimental | Legacy RSS path in [`data/pipeline.py`](data/pipeline.py) |
| **Paid APIs** | Stub | [`data/providers/stub_paid.py`](data/providers/stub_paid.py) |
| **Auth** | Optional | Off by default; set `AUTH_ENABLED=true` (demo user — change before any public deploy) |

---

## Quick start

**Prerequisites:** Python 3.11+, pip. SQLite works out of the box; PostgreSQL optional for production.

```bash
git clone https://github.com/seanebones-lang/AppOracle-Pro.git
cd AppOracle-Pro
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/app.py
```

Open http://localhost:8501, then:

1. **Settings → Setup & API Keys** — save config (or `cp .env.example .env`)
2. **Settings → Database** — **Initialize Database** → **Load Demo Data** (or run the pipeline for live Apple charts)
3. *(Optional)* Add `GROK_API_KEY` for AI narratives on Predictions

**Streamlit Cloud:** copy [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) to `.streamlit/secrets.toml`.

Full setup and contribution workflow: **[CONTRIBUTING.md](CONTRIBUTING.md)**.

---

## Architecture

```
AppOracle-Pro/
├── app/
│   ├── app.py                 # Home dashboard
│   ├── config_manager.py      # .env read/write for open-source setup
│   ├── auth_gate.py           # Optional login gate
│   ├── ui_theme.py            # Plotly theme, lineage banners
│   └── pages/                 # 01_top_apps … 05_settings
├── data/
│   ├── pipeline.py            # Fetch, parse, upsert
│   ├── providers/             # Apple charts (live), paid (stub)
│   └── seed.py                # Demo data
├── metrics/                   # estimates, simulation, calibration stub
├── ai_simulations.py          # Grok + mock fallbacks
├── scheduler.py               # APScheduler jobs
├── models.py                  # SQLAlchemy ORM
└── tests/                     # pytest suite
```

**Deep technical reference:** [`project_knowledge.md`](project_knowledge.md) (schema, pipeline classes, historical TODOs).

---

## What's next / help wanted

We need help finishing the project. Pick an area that matches your skills and open (or comment on) a labeled issue.

| Area | Examples |
|------|----------|
| **Data sources** | Google Play provider, unify Apple feed URLs, wire paid API stubs |
| **Predictions** | Data-driven pricing/marketing UI, align Grok vs statistical MC labeling |
| **Accuracy** | Benchmark dataset + [`scripts/backtest_earnings.py`](scripts/backtest_earnings.py) |
| **UI polish** | Trust banners on all pages, empty states, static Predictions sections |
| **Tests & CI** | GitHub Actions, auth/config integration tests |
| **Platform** | Alembic migrations, REST API, CSV/JSON export |

**Start here:**

- [Good first issues](https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) — docs, tests, small fixes
- [Help wanted](https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22) — larger features (ingestion, benchmarks, CI)

---

## How to contribute

1. Read **[CONTRIBUTING.md](CONTRIBUTING.md)** (setup, roadmap, PR process).
2. Browse [issues](https://github.com/seanebones-lang/AppOracle-Pro/issues) — look for `good first issue` or `help wanted`.
3. Comment on an issue before large changes.
4. Run `pytest` and open a PR.

**We are actively looking for maintainers and contributors** — especially for ingestion, benchmarks, and test/CI work.

---

## Deployment

**Docker (recommended for a quick deploy):**

```bash
docker build -t apporacle-pro .
docker run -p 8501:8501 \
  -e DATABASE_URL="sqlite:///./apporacle.db" \
  -e GROK_API_KEY="your_key_optional" \
  apporacle-pro
```

**Railway / Supabase:** see [`railway.toml`](railway.toml) and set `DATABASE_URL` + optional `GROK_API_KEY` in the host environment. Use [`.env.example`](.env.example) as a reference.

---

## Testing

```bash
pytest tests/ -v
```

---

## Documentation

| Resource | Purpose |
|----------|---------|
| [CONTRIBUTING.md](CONTRIBUTING.md) | Setup, roadmap, how to help |
| [project_knowledge.md](project_knowledge.md) | Schema, pipeline architecture |
| [.env.example](.env.example) | Environment variable reference |

---

## License

[Apache License 2.0](LICENSE)

---

**Built with Python, Streamlit, and optional Grok AI — help us make app market research accessible to everyone.**
// Add config manager tests
