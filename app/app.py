"""
AppOracle Pro - Main Streamlit Application

A comprehensive data analytics platform for monitoring and analyzing application
metrics from Apple and Google ecosystems.

Multi-page structure with Streamlit Pages API:
- Main dashboard
- pages/01_top_apps.py: Top 10 apps by popularity and earnings
- pages/02_trends.py: Category trends and up-and-coming apps
- pages/03_analytics.py: Advanced metrics and analysis
- pages/04_predictions.py: AI-powered predictions
- pages/05_settings.py: Configuration and pipeline control

References: data/pipeline.py, scheduler.py, utils.py, models.py
"""

import streamlit as st
import os
import sys
import logging
from datetime import datetime, timedelta, date
from dotenv import load_dotenv
import pandas as pd
import plotly.express as px
from sqlalchemy.orm import Session

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import AppOracle modules
from data.pipeline import (
    PipelineOrchestrator,
    DatabaseConfig,
    DataFetcher,
)
from utils import EarningsEstimator, MetricsCalculator, DataFormatter, safe_nlargest
from app.ui_theme import apply_chart_style, plotly_config, render_lineage_banner, render_empty_state
from app.auth_gate import ensure_authenticated
from models import App, DailyMetric, AppMetric

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables (.env + optional Streamlit secrets)
load_dotenv()
try:
    from app.config_manager import ENV_PATH, apply_to_environment, read_env_file
    if ENV_PATH.is_file():
        apply_to_environment(read_env_file())
except ImportError:
    pass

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
    .earnings-high {
        color: #1f77b4;
        font-weight: bold;
    }
    .earnings-medium {
        color: #ff7f0e;
        font-weight: bold;
    }
    .earnings-low {
        color: #2ca02c;
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)


# ===========================
# Caching & Database Queries
# ===========================

@st.cache_data(ttl=3600)
def get_top_apps_by_rating(limit: int = 10) -> pd.DataFrame:
    """Get top apps by rating (cached for 1 hour)"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).order_by(App.rating.desc()).limit(limit).all()

        data = []
        for app in apps:
            earnings = EarningsEstimator.estimate_annual_earnings(
                review_count=app.review_count or 0,
                rating=app.rating or 0.0,
                category=app.category or "Unknown"
            )
            data.append({
                "name": app.name,
                "category": app.category or "Unknown",
                "rating": app.rating or 0.0,
                "reviews": app.review_count or 0,
                "annual_earnings": earnings["annual_earnings"],
                "confidence": earnings["confidence"]
            })

        session.close()
        return pd.DataFrame(data)
    except Exception as e:
        logger.error(f"Error fetching top apps: {str(e)}")
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_top_apps_by_earnings(limit: int = 10) -> pd.DataFrame:
    """Get top apps by estimated earnings (cached for 1 hour)"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).all()

        data = []
        for app in apps:
            earnings = EarningsEstimator.estimate_annual_earnings(
                review_count=app.review_count or 0,
                rating=app.rating or 0.0,
                category=app.category or "Unknown"
            )
            data.append({
                "name": app.name,
                "category": app.category or "Unknown",
                "rating": app.rating or 0.0,
                "reviews": app.review_count or 0,
                "annual_earnings": earnings["annual_earnings"],
                "downloads": earnings["estimated_downloads"],
                "confidence": earnings["confidence"]
            })

        session.close()

        df = pd.DataFrame(data)
        return safe_nlargest(df, limit, "annual_earnings")
    except Exception as e:
        logger.error(f"Error fetching top earners: {str(e)}")
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_apps_by_category() -> dict:
    """Get app counts and stats by category (cached for 1 hour)"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).all()

        category_stats = {}
        for app in apps:
            cat = app.category or "Unknown"
            if cat not in category_stats:
                category_stats[cat] = {
                    "count": 0,
                    "avg_rating": 0,
                    "total_rating": 0,
                    "total_reviews": 0,
                    "apps": []
                }

            category_stats[cat]["count"] += 1
            category_stats[cat]["total_rating"] += app.rating or 0.0
            category_stats[cat]["total_reviews"] += app.review_count or 0
            category_stats[cat]["apps"].append(app.name)

        # Calculate averages
        for cat in category_stats:
            count = category_stats[cat]["count"]
            category_stats[cat]["avg_rating"] = (
                category_stats[cat]["total_rating"] / count if count > 0 else 0
            )

        session.close()
        return category_stats
    except Exception as e:
        logger.error(f"Error fetching category stats: {str(e)}")
        return {}


@st.cache_data(ttl=3600)
def get_daily_metrics() -> pd.DataFrame:
    """Get daily metrics history (cached for 1 hour)"""
    try:
        session = DatabaseConfig.get_session()
        metrics = session.query(DailyMetric).order_by(DailyMetric.date.asc()).all()

        data = []
        for metric in metrics:
            data.append({
                "date": metric.date,
                "total_apps": metric.total_apps_tracked,
                "new_apps": metric.new_apps_discovered,
                "updated_apps": metric.updated_apps,
                "avg_rating": metric.avg_rating,
                "est_downloads": metric.total_downloads_estimate
            })

        session.close()
        return pd.DataFrame(data)
    except Exception as e:
        logger.error(f"Error fetching daily metrics: {str(e)}")
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_latest_daily_metric() -> dict:
    """Get latest daily metric (cached for 1 hour)"""
    try:
        session = DatabaseConfig.get_session()
        latest = session.query(DailyMetric).order_by(DailyMetric.date.desc()).first()
        session.close()

        if latest:
            return {
                "total_apps": latest.total_apps_tracked,
                "new_apps": latest.new_apps_discovered,
                "updated_apps": latest.updated_apps,
                "avg_rating": latest.avg_rating,
                "est_downloads": latest.total_downloads_estimate
            }
        return {}
    except Exception as e:
        logger.error(f"Error fetching latest metric: {str(e)}")
        return {}


def clear_all_caches():
    """Clear all cached data"""
    st.cache_data.clear()


# ===========================
# Main Dashboard
# ===========================

def main():
    """Main application entry point"""
    ensure_authenticated()

    try:
        from app.config_manager import config_status
        status = config_status()
        if not status["env_file_exists"]:
            st.info(
                "First time here? Open **Settings → Setup & API Keys** to configure Grok and the database "
                "without editing files by hand."
            )
    except ImportError:
        pass

    # Header
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.title("📊 AppOracle Pro")
    st.markdown("#### Data Analytics Platform for App Ecosystem Insights")
    render_lineage_banner()

    # Sidebar Configuration
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")

        # Platform selection
        platform = st.selectbox(
            "Select Platform",
            ["All Platforms", "Apple", "Google"],
            help="Filter data by app platform"
        )

        # Date range filter
        st.markdown("#### 📅 Date Range Filter")
        date_range = st.selectbox(
            "Time Period",
            ["Last 7 Days", "Last 30 Days", "Last 90 Days", "Last Year", "All Time"],
            help="Filter data by date range"
        )

        # Convert date range to start/end dates
        end_date = date.today()
        if date_range == "Last 7 Days":
            start_date = end_date - timedelta(days=7)
        elif date_range == "Last 30 Days":
            start_date = end_date - timedelta(days=30)
        elif date_range == "Last 90 Days":
            start_date = end_date - timedelta(days=90)
        elif date_range == "Last Year":
            start_date = end_date - timedelta(days=365)
        else:  # All Time
            start_date = date(2020, 1, 1)

        st.info(f"📍 Showing data from {start_date} to {end_date}")

        st.markdown("---")
        st.markdown("### 🎨 Display Options")

        show_revenue = st.toggle("💰 Show Revenue Estimates", value=True)
        show_charts = st.toggle("📈 Show Charts", value=True)

        st.markdown("---")

        # Quick actions
        if st.button("🔄 Refresh Data (Clear Cache)", use_container_width=True):
            clear_all_caches()
            st.success("✅ Cache cleared - data will refresh")
            st.rerun()

    # Main Content
    st.markdown("---")

    # Dashboard Metrics
    st.subheader("📈 Quick Metrics")

    latest_metric = get_latest_daily_metric()
    if latest_metric:
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="Total Apps",
                value=f"{latest_metric['total_apps']:,}",
                delta=f"{latest_metric['new_apps']} new"
            )

        with col2:
            st.metric(
                label="Avg Rating",
                value=f"{latest_metric['avg_rating']:.1f}⭐",
            )

        with col3:
            st.metric(
                label="Updated Today",
                value=f"{latest_metric['updated_apps']:,}",
            )

        with col4:
            est_dl = DataFormatter.format_large_number(latest_metric['est_downloads'])
            st.metric(
                label="Est. Downloads",
                value=est_dl,
            )
    else:
        st.warning("⚠️ No data available. Go to Settings to run the pipeline.")

    st.markdown("---")

    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["🏆 Top Performers", "📊 Categories", "📈 Trends"])

    # Tab 1: Top Performers
    with tab1:
        st.subheader("Top 10 Apps by Rating & Earnings")

        col1, col2 = st.columns(2)

        # Top by Rating
        with col1:
            st.markdown("### ⭐ Top by Rating")
            top_rated = get_top_apps_by_rating(10)

            if not top_rated.empty:
                display_df = top_rated[["name", "category", "rating", "reviews"]].copy()
                display_df.columns = ["App", "Category", "Rating", "Reviews"]
                display_df["Rating"] = display_df["Rating"].apply(lambda x: f"{x:.1f}⭐")
                display_df["Reviews"] = display_df["Reviews"].apply(lambda x: f"{x:,}")
                st.dataframe(display_df, use_container_width=True)
            else:
                st.info("No apps available")

        # Top by Earnings
        with col2:
            st.markdown("### 💰 Top by Earnings")
            top_earners = get_top_apps_by_earnings(10)

            if not top_earners.empty:
                display_df = top_earners[["name", "category", "rating", "annual_earnings"]].copy()
                display_df.columns = ["App", "Category", "Rating", "Annual Revenue"]
                display_df["Rating"] = display_df["Rating"].apply(lambda x: f"{x:.1f}⭐")
                display_df["Annual Revenue"] = display_df["Annual Revenue"].apply(
                    lambda x: DataFormatter.format_currency(x)
                )
                st.dataframe(display_df, use_container_width=True)
            else:
                st.info("No apps available")

    # Tab 2: Categories
    with tab2:
        st.markdown("### 📊 Apps by Category")

        category_stats = get_apps_by_category()

        if category_stats:
            cat_data = []
            for cat, stats in sorted(
                category_stats.items(),
                key=lambda x: x[1]["count"],
                reverse=True
            ):
                cat_data.append({
                    "Category": cat,
                    "App Count": stats["count"],
                    "Avg Rating": f"{stats['avg_rating']:.1f}⭐",
                    "Total Reviews": f"{stats['total_reviews']:,}"
                })

            df_cats = pd.DataFrame(cat_data)
            st.dataframe(df_cats, use_container_width=True)

            if show_charts:
                chart_df = pd.DataFrame(cat_data)
                fig = px.bar(
                    chart_df, x="Category", y="App Count",
                    title="Apps by Category", color="App Count",
                    color_continuous_scale="Blues",
                )
                st.plotly_chart(apply_chart_style(fig), use_container_width=True, config=plotly_config())
        else:
            render_empty_state("No category data", "Load demo data or run the Apple chart pipeline.")

    # Tab 3: Trends
    with tab3:
        st.markdown("### 📈 Daily Metrics Trends")

        daily_metrics = get_daily_metrics()

        if not daily_metrics.empty:
            # Filter by date range
            daily_metrics["date"] = pd.to_datetime(daily_metrics["date"])
            daily_metrics_filtered = daily_metrics[
                (daily_metrics["date"].dt.date >= start_date) &
                (daily_metrics["date"].dt.date <= end_date)
            ]

            if not daily_metrics_filtered.empty and show_charts:
                st.markdown("#### Total Apps Tracked Over Time")
                fig1 = px.line(
                    daily_metrics_filtered, x="date", y="total_apps",
                    markers=True, title="Total Apps",
                )
                st.plotly_chart(apply_chart_style(fig1), use_container_width=True, config=plotly_config())

                st.markdown("#### Average Rating Trend")
                fig2 = px.line(
                    daily_metrics_filtered, x="date", y="avg_rating",
                    markers=True, title="Avg Rating",
                )
                st.plotly_chart(apply_chart_style(fig2), use_container_width=True, config=plotly_config())

                st.markdown("#### New Apps Discovered Daily")
                fig3 = px.bar(daily_metrics_filtered, x="date", y="new_apps", title="New Apps")
                st.plotly_chart(apply_chart_style(fig3), use_container_width=True, config=plotly_config())
            else:
                st.info("No trend data available for selected date range")
        else:
            st.info("No historical data available")

    st.markdown("---")
    st.markdown(
        "📚 See **Settings** page for data pipeline control and system configuration"
    )


main()
