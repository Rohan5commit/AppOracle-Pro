"""
AppOracle Pro - Main Streamlit Application

A comprehensive data analytics platform for monitoring and analyzing application
metrics from Apple and Google ecosystems.

References: data/pipeline.py, scheduler.py, utils.py, models.py
"""

import streamlit as st
import os
import sys
import logging
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy.orm import Session

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import AppOracle modules
from data.pipeline import (
    PipelineOrchestrator,
    DatabaseConfig,
    DataFetcher,
    DataParser,
    DatabaseUpserter
)
from scheduler import SchedulerManager, start_scheduler, stop_scheduler, get_scheduler
from utils import EarningsEstimator, MetricsCalculator, DataFormatter
from models import App, DailyMetric, AppMetric

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Configure Streamlit page
st.set_page_config(
    page_title="AppOracle Pro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom CSS
st.markdown("""
    <style>
    .main {
        padding-top: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    </style>
    """, unsafe_allow_html=True)


def main():
    """Main application entry point"""

    # Header
    st.title("📊 AppOracle Pro")
    st.markdown("#### Data Analytics Platform for App Ecosystem Insights")

    # Sidebar navigation
    with st.sidebar:
        st.markdown("### Navigation")
        page = st.radio(
            "Select a page:",
            [
                "Dashboard",
                "Apps Browser",
                "Trends Analysis",
                "Analytics",
                "Settings"
            ]
        )

        st.markdown("---")
        st.markdown("### About")
        st.info("""
        **AppOracle Pro** monitors and analyzes trends from:
        - 🍎 Apple App Store
        - 🔍 Google Challenges

        Track metrics, discover patterns, and gain insights.
        """)

    # Page routing
    if page == "Dashboard":
        show_dashboard()
    elif page == "Apps Browser":
        show_apps_browser()
    elif page == "Trends Analysis":
        show_trends_analysis()
    elif page == "Analytics":
        show_analytics()
    elif page == "Settings":
        show_settings()


def show_dashboard():
    """Dashboard page"""
    st.header("Dashboard")

    try:
        session = DatabaseConfig.get_session()

        # Get latest daily metrics
        latest_metric = session.query(DailyMetric).order_by(DailyMetric.date.desc()).first()

        if latest_metric:
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric(
                    label="Total Apps Tracked",
                    value=f"{latest_metric.total_apps_tracked:,}",
                    delta=f"{latest_metric.new_apps_discovered} new"
                )

            with col2:
                st.metric(
                    label="Avg Rating",
                    value=f"{latest_metric.avg_rating:.1f}/5",
                )

            with col3:
                st.metric(
                    label="Updated Today",
                    value=f"{latest_metric.updated_apps:,}",
                )

            with col4:
                est_downloads = DataFormatter.format_large_number(latest_metric.total_downloads_estimate)
                st.metric(
                    label="Est. Total Downloads",
                    value=est_downloads,
                )
        else:
            st.warning("⚠️ No data available yet. Run the data pipeline from Settings.")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric(label="Total Apps Tracked", value="0")
            with col2:
                st.metric(label="Avg Rating", value="0.0")
            with col3:
                st.metric(label="Updated Today", value="0")
            with col4:
                st.metric(label="Est. Downloads", value="0")

        st.markdown("---")

        # Top apps by rating
        st.subheader("Top 10 Apps by Rating")
        top_apps = session.query(App).order_by(App.rating.desc()).limit(10).all()

        if top_apps:
            apps_data = []
            for app in top_apps:
                earnings = EarningsEstimator.estimate_annual_earnings(
                    review_count=app.review_count,
                    rating=app.rating,
                    category=app.category or "Unknown"
                )
                apps_data.append({
                    "Name": app.name,
                    "Category": app.category or "Unknown",
                    "Rating": f"{app.rating:.1f}⭐",
                    "Reviews": f"{app.review_count:,}",
                    "Est. Annual Revenue": DataFormatter.format_currency(earnings["annual_earnings"])
                })

            st.dataframe(pd.DataFrame(apps_data), use_container_width=True)
        else:
            st.info("📱 No apps in database yet.")

        session.close()

    except Exception as e:
        st.error(f"Error loading dashboard: {str(e)}")
        logger.error(f"Dashboard error: {str(e)}")


def show_apps_browser():
    """Apps browser page"""
    st.header("Apps Browser")

    col1, col2 = st.columns(2)

    with col1:
        category_filter = st.selectbox(
            "Filter by Category",
            ["All", "Games", "Productivity", "Social", "Entertainment", "Education"]
        )

    with col2:
        sort_by = st.selectbox(
            "Sort by",
            ["Rating", "Downloads", "Reviews", "Recently Updated"]
        )

    st.info("📱 Apps list will be displayed here once database is configured.")


def show_trends_analysis():
    """Trends analysis page"""
    st.header("Trends Analysis")

    time_range = st.slider(
        "Select time range (days)",
        min_value=7,
        max_value=365,
        value=30,
        step=7
    )

    st.info(f"📊 Analyzing trends over the last {time_range} days. Implementation pending.")


def show_analytics():
    """Analytics page"""
    st.header("Advanced Analytics")

    col1, col2 = st.columns(2)

    with col1:
        metric_type = st.selectbox(
            "Select Metric",
            ["Earnings Estimate", "Popularity Index", "Growth Rate", "Category Distribution"]
        )

    with col2:
        min_reviews = st.number_input("Min Reviews", min_value=0, value=1000, step=100)

    try:
        session = DatabaseConfig.get_session()

        if metric_type == "Earnings Estimate":
            st.subheader("💰 Top Apps by Estimated Annual Revenue")

            apps = session.query(App).filter(App.review_count >= min_reviews).all()

            if apps:
                earnings_data = []
                for app in apps[:20]:  # Top 20
                    earnings = EarningsEstimator.estimate_annual_earnings(
                        review_count=app.review_count,
                        rating=app.rating,
                        category=app.category or "Unknown"
                    )
                    earnings_data.append({
                        "App": app.name[:30],
                        "Category": app.category or "Unknown",
                        "Rating": f"{app.rating:.1f}",
                        "Reviews": app.review_count,
                        "Est. Downloads": DataFormatter.format_large_number(earnings["estimated_downloads"]),
                        "Annual Revenue": DataFormatter.format_currency(earnings["annual_earnings"]),
                        "Confidence": earnings["confidence"]
                    })

                df = pd.DataFrame(earnings_data)
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No apps with sufficient reviews to analyze.")

        elif metric_type == "Popularity Index":
            st.subheader("⭐ App Popularity Ranking")

            apps = session.query(App).filter(App.review_count >= min_reviews).all()

            if apps:
                popularity_data = []
                for app in apps[:20]:
                    pop_index = MetricsCalculator.calculate_popularity_index(
                        rating=app.rating,
                        review_count=app.review_count,
                        rank=app.current_rank
                    )
                    popularity_data.append({
                        "App": app.name[:30],
                        "Category": app.category or "Unknown",
                        "Popularity Score": f"{pop_index:.1f}/100",
                        "Rating": f"{app.rating:.1f}⭐",
                        "Reviews": f"{app.review_count:,}"
                    })

                df = pd.DataFrame(popularity_data)
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No apps to analyze.")

        elif metric_type == "Category Distribution":
            st.subheader("📊 Apps by Category")

            apps = session.query(App).all()
            if apps:
                category_counts = {}
                for app in apps:
                    cat = app.category or "Unknown"
                    category_counts[cat] = category_counts.get(cat, 0) + 1

                df = pd.DataFrame([
                    {"Category": cat, "Count": count}
                    for cat, count in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
                ])
                st.bar_chart(df.set_index("Category"))
            else:
                st.info("No apps in database.")

        session.close()

    except Exception as e:
        st.error(f"Error loading analytics: {str(e)}")
        logger.error(f"Analytics error: {str(e)}")


def show_settings():
    """Settings and configuration page"""
    st.header("Settings & Configuration")

    # Database Configuration
    st.subheader("🗄️ Database Configuration")
    db_url = os.getenv("DATABASE_URL", "sqlite:///./apporacle.db")
    st.text_input("Database URL:", value=db_url, disabled=True)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Initialize Database", use_container_width=True):
            try:
                DatabaseConfig.init_db()
                st.success("✅ Database initialized successfully")
            except Exception as e:
                st.error(f"❌ Failed to initialize database: {str(e)}")

    with col2:
        if st.button("📊 Test Database Connection", use_container_width=True):
            try:
                session = DatabaseConfig.get_session()
                result = session.execute("SELECT 1")
                session.close()
                st.success("✅ Database connection successful")
            except Exception as e:
                st.error(f"❌ Database connection failed: {str(e)}")

    st.markdown("---")

    # Data Pipeline Control
    st.subheader("🔄 Data Pipeline Control")

    st.markdown("Manually trigger data collection from RSS feeds:")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("📱 Fetch Apple Data", use_container_width=True):
            with st.spinner("Fetching Apple data..."):
                try:
                    apple_data = DataFetcher.fetch_apple_rss()
                    if apple_data.get("error"):
                        st.error(f"❌ Error: {apple_data['error']}")
                    else:
                        st.success(f"✅ Fetched {len(apple_data['entries'])} entries from Apple")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

    with col2:
        if st.button("🔍 Fetch Google Data", use_container_width=True):
            with st.spinner("Fetching Google data..."):
                try:
                    google_data = DataFetcher.fetch_google_top()
                    if google_data.get("error"):
                        st.error(f"❌ Error: {google_data['error']}")
                    else:
                        st.success(f"✅ Fetched {len(google_data['entries'])} entries from Google")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

    with col3:
        if st.button("🚀 Run Full Pipeline", use_container_width=True):
            with st.spinner("Running full pipeline..."):
                try:
                    results = PipelineOrchestrator.run_full_pipeline(apple=True, google=True)
                    st.success("✅ Pipeline executed successfully")

                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.metric(
                            "Apple Inserted",
                            results["apple"].get("inserted", 0)
                        )
                        st.metric(
                            "Google Inserted",
                            results["google"].get("inserted", 0)
                        )
                    with col_b:
                        st.metric(
                            "Apple Updated",
                            results["apple"].get("updated", 0)
                        )
                        st.metric(
                            "Google Updated",
                            results["google"].get("updated", 0)
                        )
                except Exception as e:
                    st.error(f"❌ Pipeline failed: {str(e)}")
                    logger.error(f"Pipeline error: {str(e)}")

    st.markdown("---")

    # Scheduler Control
    st.subheader("⏰ Scheduler Control")

    scheduler = get_scheduler()
    scheduler_running = scheduler.is_running()

    col1, col2 = st.columns(2)

    with col1:
        if st.button("▶️ Start Scheduler", use_container_width=True, disabled=scheduler_running):
            try:
                start_scheduler()
                st.success("✅ Scheduler started")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Failed to start scheduler: {str(e)}")

    with col2:
        if st.button("⏹️ Stop Scheduler", use_container_width=True, disabled=not scheduler_running):
            try:
                stop_scheduler()
                st.success("✅ Scheduler stopped")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Failed to stop scheduler: {str(e)}")

    # Scheduler status
    if scheduler_running:
        st.success("🟢 Scheduler is RUNNING")
        jobs = scheduler.get_jobs()
        if jobs:
            st.markdown("**Scheduled Jobs:**")
            for job in jobs:
                st.markdown(f"  • **{job.name}** - Next run: {job.next_run_time}")
    else:
        st.warning("🔴 Scheduler is STOPPED")

    st.markdown("---")

    # Data Sources
    st.subheader("📡 Data Sources")
    st.markdown("""
    - **Apple RSS Feed**: [https://rss.apple.com/feeds/apps/](https://rss.apple.com/feeds/apps/)
      - Daily App Store updates
      - Respects terms of service and rate limits

    - **Google Challenges**: [https://www.google.com/feeds/apps/](https://www.google.com/feeds/apps/)
      - Development challenges and announcements
      - Respects terms of service and rate limits
    """)

    st.markdown("---")

    # About
    st.subheader("ℹ️ About AppOracle Pro")
    st.markdown("""
    **AppOracle Pro v1.0**

    A comprehensive data analytics platform for the app ecosystem.

    **Built with:**
    - Streamlit for interactive UI
    - SQLAlchemy for data persistence
    - Pandas for data analysis and manipulation
    - Plotly for visualizations
    - APScheduler for background job scheduling
    - Feedparser for RSS feed parsing

    **Features:**
    - Real-time data collection from RSS feeds
    - Earnings estimation and revenue analysis
    - Trend analysis and popularity metrics
    - Historical data snapshots
    - Scheduled automated data collection

    See `README.md` and `project_knowledge.md` for full documentation.

    **Data Note:** All data collection respects RSS feed terms of service and includes
    appropriate User-Agent headers and rate limiting.
    """)


if __name__ == "__main__":
    main()
