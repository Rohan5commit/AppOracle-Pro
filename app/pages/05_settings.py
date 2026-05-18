"""
Settings Page - AppOracle Pro

Configuration, pipeline control, and system management.

References: data/pipeline.py, scheduler.py
"""

import streamlit as st
import sys
import os
import logging

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from data.pipeline import (
    DatabaseConfig,
    PipelineOrchestrator,
    DataFetcher,
)
from sqlalchemy import text
from scheduler import get_scheduler, start_scheduler, stop_scheduler
from data.seed import seed_demo_data
from data.health import get_ingest_health
from ai_simulations import GrokSimulator
from app.config_manager import (
    PUBLIC_CONFIG,
    config_status,
    get as cfg_get,
    mask_secret,
    read_env_file,
    save_env_file,
)

def _resolve_ai_provider() -> str:
    try:
        from ai_simulations import resolve_ai_provider
        return resolve_ai_provider()
    except ImportError:
        return os.getenv("AI_PROVIDER", "auto").lower()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Settings - AppOracle Pro",
    page_icon="⚙️",
    layout="wide"
)

from app.auth_gate import ensure_authenticated
ensure_authenticated()

st.title("⚙️ Settings & Configuration")
st.markdown("#### System configuration, data pipeline control, and scheduler management")

# Create tabs
tab_setup, tab1, tab2, tab3, tab4 = st.tabs(
    ["🔑 Setup & API Keys", "🗄️ Database", "🔄 Pipeline", "⏰ Scheduler", "ℹ️ About"]
)

# ===========================
# Tab 0: Setup & API Keys (open-source friendly)
# ===========================

with tab_setup:
    st.subheader("🔑 Setup & API Keys")
    status = config_status()

    st.markdown(
        "Configure AppOracle Pro in the browser. Values are saved to `.env` in the project root "
        "(gitignored) and applied immediately—no terminal editing required."
    )

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.metric("Config file", "Found" if status["env_file_exists"] else "Will be created")
    with col_b:
        st.metric("Grok", "Ready" if status["grok_configured"] else "Optional")
    with col_c:
        st.metric("AI mode", _resolve_ai_provider())

    st.caption(f"Path: `{status['env_path']}` · For Streamlit Cloud, use `.streamlit/secrets.toml` instead.")

    with st.expander("Quick start checklist", expanded=not status["env_file_exists"]):
        st.markdown(
            """
            1. **Save API keys** below (Grok is optional; stats still work without it).
            2. **Database** tab → **Initialize Database**.
            3. **Database** tab → **Load Demo Data** (or run pipeline for live Apple charts).
            4. Explore **Top Apps**, **Trends**, and **Predictions**.
            """
        )

    file_values = read_env_file()
    form_values = {}

    with st.form("api_keys_form"):
        st.markdown("### API keys & environment")
        for key, meta in PUBLIC_CONFIG.items():
            current = cfg_get(key, file_values.get(key, ""))
            if meta.get("options"):
                idx = meta["options"].index(current) if current in meta["options"] else 0
                form_values[key] = st.selectbox(
                    meta["label"],
                    meta["options"],
                    index=idx,
                    help=meta.get("help"),
                )
            elif meta.get("secret"):
                form_values[key] = st.text_input(
                    meta["label"],
                    value=current if current and current != "your_grok_api_key_here" else "",
                    type="password",
                    help=meta.get("help"),
                    placeholder=meta.get("placeholder", ""),
                )
            else:
                form_values[key] = st.text_input(
                    meta["label"],
                    value=current,
                    help=meta.get("help"),
                    placeholder=meta.get("placeholder", ""),
                )

        save_clicked = st.form_submit_button("💾 Save configuration", use_container_width=True)

    if save_clicked:
        updates = {k: v for k, v in form_values.items() if v is not None}
        try:
            path = save_env_file(updates)
            st.session_state.pop("app_config_overrides", None)
            st.success(f"Configuration saved to `{path}`")
            st.cache_data.clear()
        except Exception as e:
            st.error(f"Could not save configuration: {e}")
            logger.error("Config save error: %s", e)

    st.markdown("### Current values (masked)")
    for key, meta in PUBLIC_CONFIG.items():
        val = cfg_get(key, "")
        display = mask_secret(val) if meta.get("secret") else (val or "(not set)")
        st.text(f"{meta['label']}: {display}")

    st.markdown("### Test connections")
    if st.button("Test Grok connection", use_container_width=True):
        result = GrokSimulator().test_connection()
        if result.get("ok"):
            st.success(result.get("message", "OK"))
        else:
            st.warning(result.get("message", "Unavailable"))

# ===========================
# Tab 1: Database Configuration
# ===========================

with tab1:
    st.subheader("🗄️ Database Configuration")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Database Connection")
        db_url = cfg_get("DATABASE_URL", "sqlite:///./apporacle.db")
        st.text_input("Database URL", value=db_url, disabled=True)
        st.caption("Edit in **Setup & API Keys** tab, then re-initialize if you change database type.")

        st.markdown("### Quick Actions")

        col1_db, col2_db, col3_db = st.columns(3)

        with col1_db:
            if st.button("🔄 Initialize Database", use_container_width=True):
                try:
                    with st.spinner("Initializing database..."):
                        DatabaseConfig.init_db()
                    st.success("✅ Database initialized successfully")
                except Exception as e:
                    st.error(f"❌ Initialization failed: {str(e)}")
                    logger.error(f"DB init error: {str(e)}")

        with col2_db:
            if st.button("📊 Test Connection", use_container_width=True):
                try:
                    with st.spinner("Testing connection..."):
                        session = DatabaseConfig.get_session()
                        session.execute(text("SELECT 1"))
                        session.close()
                    st.success("✅ Connection successful")
                except Exception as e:
                    st.error(f"❌ Connection failed: {str(e)}")
                    logger.error(f"Connection error: {str(e)}")

        with col3_db:
            if st.button("🌱 Load Demo Data", use_container_width=True):
                try:
                    with st.spinner("Loading demo apps and metrics..."):
                        result = seed_demo_data(force=True)
                    if result.get("skipped"):
                        st.info("Demo data already present. Use force reload from pipeline tab if needed.")
                    else:
                        st.success(
                            f"✅ Loaded {result.get('apps', 0)} apps, "
                            f"{result.get('metrics', 0)} metrics, "
                            f"{result.get('daily_metrics', 0)} daily records"
                        )
                        st.cache_data.clear()
                except Exception as e:
                    st.error(f"❌ Demo data load failed: {str(e)}")
                    logger.error("Seed error: %s", e)

        st.markdown("### Ingest Health")
        health = get_ingest_health()
        st.metric("Apps tracked", health["total_apps"])
        st.metric("Apps with reviews", f"{health['apps_with_reviews_pct']}%")
        if health.get("last_ingest"):
            st.caption(f"Last ingest: {health['last_ingest']}")
        for feed in health.get("feeds", []):
            st.text(f"{feed['name']}: {feed['status']} — {feed.get('error') or 'OK'}")

        st.markdown("### Grok AI")
        st.caption(f"Active provider: **{_resolve_ai_provider()}** — configure in **Setup & API Keys**.")

    with col2:
        st.markdown("### Database Information")
        st.info(
            "**Current Configuration**:\n\n"
            f"**URL**: {db_url}\n\n"
            "**Supported Databases**:\n"
            "- SQLite (default, file-based)\n"
            "- PostgreSQL (recommended for production)\n"
            "- MySQL/MariaDB\n\n"
            "**Tables**:\n"
            "- apps (tracked applications)\n"
            "- app_metrics (time-series data)\n"
            "- daily_metrics (aggregated stats)\n"
            "- rss_feeds (feed sources)\n"
            "- data_snapshots (backups)"
        )

# ===========================
# Tab 2: Data Pipeline Control
# ===========================

with tab2:
    st.subheader("🔄 Data Pipeline Control")
    st.markdown("Manually trigger data collection from RSS feeds")

    st.markdown("### Quick Actions")

    col1, col2, col3 = st.columns(3)

    # Apple fetch button
    with col1:
        if st.button("📱 Fetch Apple Data", use_container_width=True):
            with st.spinner("Fetching Apple RSS feed..."):
                try:
                    apple_data = DataFetcher.fetch_apple_rss()

                    if apple_data.get("error"):
                        st.error(f"❌ Error: {apple_data['error']}")
                    else:
                        entry_count = len(apple_data.get("entries", []))
                        st.success(f"✅ Successfully fetched {entry_count} entries")

                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.metric("Entries", entry_count)
                        with col_b:
                            st.metric("Status", "✓ Active")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    logger.error(f"Apple fetch error: {str(e)}")

    # Google fetch button
    with col2:
        if st.button("🔍 Fetch Google Data", use_container_width=True):
            with st.spinner("Fetching Google feed..."):
                try:
                    google_data = DataFetcher.fetch_google_top()

                    if google_data.get("error"):
                        st.error(f"❌ Error: {google_data['error']}")
                    else:
                        entry_count = len(google_data.get("entries", []))
                        st.success(f"✅ Successfully fetched {entry_count} entries")

                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.metric("Entries", entry_count)
                        with col_b:
                            st.metric("Status", "✓ Active")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    logger.error(f"Google fetch error: {str(e)}")

    # Full pipeline button
    with col3:
        if st.button("🚀 Run Full Pipeline", use_container_width=True):
            with st.spinner("Running full pipeline..."):
                try:
                    results = PipelineOrchestrator.run_full_pipeline(apple=True, google=True)
                    st.success("✅ Pipeline executed successfully")

                    # Display results
                    col_a1, col_a2 = st.columns(2)
                    with col_a1:
                        st.subheader("Apple Results")
                        st.metric("Inserted", results["apple"].get("inserted", 0))
                        st.metric("Updated", results["apple"].get("updated", 0))
                        st.metric("Errors", results["apple"].get("errors", 0))

                    with col_a2:
                        st.subheader("Google Results")
                        st.metric("Inserted", results["google"].get("inserted", 0))
                        st.metric("Updated", results["google"].get("updated", 0))
                        st.metric("Errors", results["google"].get("errors", 0))

                    if results.get("daily_metrics", {}).get("success"):
                        st.success("✅ Daily metrics calculated")
                    else:
                        st.warning("⚠️ Daily metrics calculation skipped")

                except Exception as e:
                    st.error(f"❌ Pipeline failed: {str(e)}")
                    logger.error(f"Pipeline error: {str(e)}")

    st.markdown("---")

    st.markdown("### Pipeline Information")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Data Sources**")
        st.markdown("""
        - **Apple RSS**: https://rss.apple.com/feeds/apps/
          - Daily App Store updates
          - Includes rankings, ratings, descriptions

        - **Google Feeds**: https://www.google.com/feeds/apps/
          - Development challenges
          - Announcements and updates
        """)

    with col2:
        st.markdown("**Pipeline Steps**")
        st.markdown("""
        1. **Fetch**: Collect data from RSS feeds
        2. **Parse**: Extract and structure data
        3. **Normalize**: Clean and validate entries
        4. **Upsert**: Store in database (insert/update)
        5. **Calculate**: Aggregate daily metrics

        Each step includes error handling and logging.
        """)

# ===========================
# Tab 3: Scheduler Configuration
# ===========================

with tab3:
    st.subheader("⏰ Background Scheduler Control")

    scheduler = get_scheduler()
    is_running = scheduler.is_running()

    col1, col2 = st.columns(2)

    # Scheduler control buttons
    with col1:
        if st.button(
            "▶️ Start Scheduler",
            use_container_width=True,
            disabled=is_running,
            key="start_btn"
        ):
            try:
                with st.spinner("Starting scheduler..."):
                    start_scheduler()
                st.success("✅ Scheduler started")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Failed to start: {str(e)}")
                logger.error(f"Scheduler start error: {str(e)}")

    with col2:
        if st.button(
            "⏹️ Stop Scheduler",
            use_container_width=True,
            disabled=not is_running,
            key="stop_btn"
        ):
            try:
                with st.spinner("Stopping scheduler..."):
                    stop_scheduler()
                st.success("✅ Scheduler stopped")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Failed to stop: {str(e)}")
                logger.error(f"Scheduler stop error: {str(e)}")

    st.markdown("---")

    # Status
    st.markdown("### Scheduler Status")

    if is_running:
        st.success("🟢 **RUNNING** - Scheduled jobs are active")

        jobs = scheduler.get_jobs()
        if jobs:
            st.markdown("**Scheduled Jobs**:")

            for job in jobs:
                col_j1, col_j2 = st.columns([2, 1])

                with col_j1:
                    st.markdown(f"**{job.name}** (ID: `{job.id}`)")

                with col_j2:
                    if job.next_run_time:
                        st.text(f"Next run: {job.next_run_time.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            st.info("No scheduled jobs configured")

    else:
        st.warning("🔴 **STOPPED** - Scheduled jobs are inactive")

    st.markdown("---")

    st.markdown("### Default Scheduled Jobs")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### Daily Pipeline")
        st.markdown("""
        **Schedule**: 2:00 AM UTC daily

        **Function**: Fetch and process data from Apple and Google

        **Output**: Updates apps, metrics, and snapshots
        """)

    with col2:
        st.markdown("#### Weekly Snapshot")
        st.markdown("""
        **Schedule**: Sundays 3:00 AM UTC

        **Function**: Create full data backup

        **Output**: Stored in data_snapshots table
        """)

    with col3:
        st.markdown("#### Feed Status Check")
        st.markdown("""
        **Schedule**: Every 6 hours

        **Function**: Monitor RSS feed health

        **Output**: Status in rss_feeds table
        """)

# ===========================
# Tab 4: About
# ===========================

with tab4:
    st.subheader("ℹ️ About AppOracle Pro")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### System Information")
        st.markdown("""
        **Version**: 1.0.0

        **Created**: January 2024

        **License**: MIT

        **Repository**: https://github.com/seanebones-lang/AppOracle-Pro
        """)

    with col2:
        st.markdown("### Technology Stack")
        st.markdown("""
        - **Frontend**: Streamlit 1.57.0
        - **Backend**: Python 3.11+, SQLAlchemy 2.0.49
        - **Data**: Pandas 3.0, NumPy 2.4, SciPy
        - **Visualization**: Plotly 6.7
        - **Scheduling**: APScheduler 3.11
        - **Database**: PostgreSQL, MySQL, SQLite
        """)

    st.markdown("---")

    st.markdown("### Features")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        ✅ Real-time RSS feed data collection
        ✅ Comprehensive earnings estimation
        ✅ Market trend analysis
        ✅ Category performance tracking
        ✅ Historical data preservation
        """)

    with col2:
        st.markdown("""
        ✅ Interactive Plotly visualizations
        ✅ Streamlit caching for performance
        ✅ Background job scheduling
        ✅ Multi-database support
        ✅ Detailed logging and error handling
        """)

    st.markdown("---")

    st.markdown("### Documentation")

    st.info("""
    **Full documentation available in**:
    - `README.md` - Project overview and setup
    - `project_knowledge.md` - Database schema, architecture, and TODOs
    - `Dockerfile` - Container deployment
    - Source code docstrings - Function and module documentation
    """)

    st.markdown("---")

    st.markdown("### Support")

    st.markdown("""
    For issues, questions, or contributions:
    - Open an issue on GitHub
    - Check existing documentation
    - Review source code comments
    - Check logs in `scheduler.py` output
    """)
