# Contributing to AppOracle Pro

Thank you for helping make open-source app market intelligence accessible. This guide covers local setup, how to pick work, and a simple roadmap.

## Quick links

- [README](README.md) — vision and what's working today
- [Issues](https://github.com/seanebones-lang/AppOracle-Pro/issues)
- [Good first issues](https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
- [Help wanted](https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22)

---

## Development setup

### Prerequisites

- Python **3.11+**
- `git`
- Optional: Docker, PostgreSQL (SQLite is enough for most contributions)

### 1. Fork and clone

```bash
git clone https://github.com/YOUR_USERNAME/AppOracle-Pro.git
cd AppOracle-Pro
git remote add upstream https://github.com/seanebones-lang/AppOracle-Pro.git
```

### 2. Virtual environment and dependencies

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configuration

**Option A — in the app (easiest):**

```bash
streamlit run app/app.py
```

Open **Settings → Setup & API Keys**, save values (written to `.env`, gitignored).

**Option B — manual:**

```bash
cp .env.example .env
# Edit .env as needed
```

| Variable | Required | Purpose |
|----------|----------|---------|
| `DATABASE_URL` | No (default SQLite) | Database connection |
| `GROK_API_KEY` | No | AI narratives; mock mode without it |
| `AI_PROVIDER` | No | `auto` \| `grok` \| `mock` |
| `ITUNES_RSS_COUNTRY` | No | Apple chart region (default `us`) |
| `AUTH_ENABLED` | No | `false` by default |

### 4. Initialize data

In the app: **Settings → Database → Initialize Database → Load Demo Data**

Or from the shell:

```bash
python -c "from data.pipeline import DatabaseConfig; DatabaseConfig.init_db()"
```

### 5. Run tests

```bash
pytest tests/ -v
```

All tests should pass before opening a PR.

---

## How to contribute

1. **Find work** — Check [good first issue](https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) or [help wanted](https://github.com/seanebones-lang/AppOracle-Pro/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22) labels.
2. **Claim it** — Comment on the issue so others know you're on it.
3. **Branch** — `git checkout -b feature/short-description`
4. **Change** — Keep PRs focused; match existing code style.
5. **Test** — `pytest tests/ -v`
6. **PR** — Describe what changed and link the issue (`Fixes #123`).

### Code guidelines

- Python 3.11+; type hints where practical
- Reuse existing modules (`metrics/`, `data/providers/`, `app/config_manager.py`)
- Do not commit `.env`, databases, or API keys
- Label heuristic/demo behavior honestly in UI and docs
- Add or update tests for logic changes

### Reporting bugs

Open an [issue](https://github.com/seanebones-lang/AppOracle-Pro/issues/new) with:

- What you expected vs what happened
- Steps to reproduce
- OS, Python version, and relevant logs

---

## Roadmap

High-level priorities. See GitHub issues for tracked tasks.

### Done (v1.0 baseline)

- [x] Streamlit multi-page dashboards
- [x] Apple chart ingestion (`AppleChartProvider`)
- [x] Data pipeline, scheduler, demo seed
- [x] Heuristic earnings + statistical category simulation
- [x] Grok integration with mock fallback
- [x] In-app config (`config_manager`) and Docker image
- [x] Pytest suite (pipeline, metrics, ingestion, AI)

### In progress / help wanted

**Data & ingestion**

- [ ] Google Play provider (mirror `AppleChartProvider`)
- [ ] Unify Apple feed URLs (`DataFetcher` vs `AppleChartProvider` vs `.env.example`)
- [ ] Implement `PaidAPIProvider` (Appfigures, Sensor Tower, App Store Connect)
- [ ] Alembic migrations (replace SQLite-only schema patches)

**Predictions & AI**

- [ ] Replace static Predictions UI sections with data-driven or clearly labeled templates
- [ ] Separate labeling: statistical MC vs Grok LLM vs mock
- [ ] Fix `PredictionRun` source metadata in scheduler

**Accuracy & trust**

- [ ] Labeled benchmark dataset for earnings
- [ ] Finish `scripts/backtest_earnings.py` and document results before any accuracy claims
- [ ] Wire `metrics/calibration.py` to real overrides when paid keys exist

**UI & UX**

- [ ] Lineage/trust banners on every page (`app/ui_theme.py`)
- [ ] Empty states and onboarding polish

**Platform**

- [ ] GitHub Actions CI (`pytest` on PR)
- [ ] REST API and CSV/JSON export
- [ ] `SECURITY.md` vulnerability reporting process

### Good first contributions

- Fix docs or broken links
- Add tests for `app/config_manager.py`
- Improve empty states on a single page
- Add issue templates or CI workflow skeleton
- Clarify mock vs live data in UI captions

---

## Project layout (for contributors)

| Path | Role |
|------|------|
| `app/app.py` | Home dashboard |
| `app/pages/` | Sidebar pages |
| `app/config_manager.py` | Read/write `.env` from Settings |
| `data/pipeline.py` | Core ingest and DB |
| `data/providers/` | Store-specific fetchers |
| `metrics/` | Estimates and simulation |
| `ai_simulations.py` | Grok + mocks |
| `scheduler.py` | Background jobs |
| `tests/` | Pytest |

Details: [`project_knowledge.md`](project_knowledge.md).

---

## Questions?

Open a [GitHub Issue](https://github.com/seanebones-lang/AppOracle-Pro/issues) or start a [Discussion](https://github.com/seanebones-lang/AppOracle-Pro/discussions) if enabled.

We appreciate every PR, issue, and idea. Thank you for helping finish AppOracle Pro.
