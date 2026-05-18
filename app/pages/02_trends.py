"""
Trends Page - AppOracle Pro

Displays market trends, category analysis, and up-and-coming apps.

References: data/pipeline.py, utils.py, models.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
import logging
from datetime import date, timedelta

logger = logging.getLogger(__name__)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from data.pipeline import DatabaseConfig
from utils import EarningsEstimator, MetricsCalculator, DataFormatter, safe_sort_values, safe_nlargest
from metrics.simulation import simulate_all_categories
from data.pipeline import DatabaseConfig
from models import App, DailyMetric, AppMetric

st.set_page_config(
    page_title="Trends - AppOracle Pro",
    page_icon="📈",
    layout="wide"
)

from app.auth_gate import ensure_authenticated
ensure_authenticated()

st.title("📈 Market Trends")
st.markdown("#### Analyze app market trends, categories, and emerging opportunities")

# ===========================
# Caching Functions
# ===========================

@st.cache_data(ttl=3600)
def get_category_analysis() -> pd.DataFrame:
    """Get category-level analysis (cached for 1 hour)"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).all()

        category_data = {}
        for app in apps:
            cat = app.category or "Unknown"

            if cat not in category_data:
                category_data[cat] = {
                    "count": 0,
                    "avg_rating": 0,
                    "total_rating": 0,
                    "avg_reviews": 0,
                    "total_reviews": 0,
                    "total_earnings": 0,
                    "avg_earnings": 0,
                    "apps": []
                }

            earnings = EarningsEstimator.estimate_annual_earnings(
                review_count=app.review_count or 0,
                rating=app.rating or 0.0,
                category=cat
            )

            category_data[cat]["count"] += 1
            category_data[cat]["total_rating"] += app.rating or 0.0
            category_data[cat]["total_reviews"] += app.review_count or 0
            category_data[cat]["total_earnings"] += earnings["annual_earnings"]
            category_data[cat]["apps"].append(app.name)

        # Calculate averages
        for cat in category_data:
            count = category_data[cat]["count"]
            category_data[cat]["avg_rating"] = (
                category_data[cat]["total_rating"] / count if count > 0 else 0
            )
            category_data[cat]["avg_reviews"] = (
                category_data[cat]["total_reviews"] / count if count > 0 else 0
            )
            category_data[cat]["avg_earnings"] = (
                category_data[cat]["total_earnings"] / count if count > 0 else 0
            )

        session.close()

        # Convert to DataFrame
        rows = []
        for cat, data in category_data.items():
            rows.append({
                "category": cat,
                "app_count": data["count"],
                "avg_rating": data["avg_rating"],
                "avg_reviews": data["avg_reviews"],
                "total_earnings": data["total_earnings"],
                "avg_earnings": data["avg_earnings"]
            })

        return pd.DataFrame(rows)
    except Exception as e:
        logger.error("Error fetching category analysis: %s", e)
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_up_and_coming_apps(threshold_reviews: int = 5000, min_rating: float = 3.5) -> pd.DataFrame:
    """Get up-and-coming apps (high potential, low volume)"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).filter(
            App.review_count >= threshold_reviews,
            App.review_count < threshold_reviews * 10,
            App.rating >= min_rating
        ).order_by(App.rating.desc()).all()

        data = []
        for app in apps:
            earnings = EarningsEstimator.estimate_annual_earnings(
                review_count=app.review_count or 0,
                rating=app.rating or 0.0,
                category=app.category or "Unknown"
            )
            pop_index = MetricsCalculator.calculate_popularity_index(
                rating=app.rating or 0.0,
                review_count=app.review_count or 0
            )
            data.append({
                "name": app.name,
                "category": app.category or "Unknown",
                "rating": app.rating or 0.0,
                "reviews": app.review_count or 0,
                "annual_earnings": earnings["annual_earnings"],
                "popularity_index": pop_index
            })

        session.close()
        return pd.DataFrame(data)
    except Exception as e:
        logger.error("Error fetching up-and-coming apps: %s", e)
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_daily_metrics_history() -> pd.DataFrame:
    """Get daily metrics for trend analysis"""
    try:
        session = DatabaseConfig.get_session()
        metrics = session.query(DailyMetric).order_by(DailyMetric.date.asc()).all()

        data = []
        for metric in metrics:
            data.append({
                "date": metric.date,
                "total_apps": metric.total_apps_tracked,
                "new_apps": metric.new_apps_discovered,
                "avg_rating": metric.avg_rating,
                "est_downloads": metric.total_downloads_estimate
            })

        session.close()
        return pd.DataFrame(data)
    except Exception as e:
        logger.error("Error fetching metrics history: %s", e)
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_market_maturity() -> pd.DataFrame:
    """Categorize apps by market maturity (reviews as proxy)"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).all()

        maturity_bins = {
            "Emerging": [],      # <1K reviews
            "Growing": [],       # 1K-10K reviews
            "Established": [],   # 10K-100K reviews
            "Dominant": []       # >100K reviews
        }

        for app in apps:
            reviews = app.review_count or 0
            if reviews < 1000:
                maturity_bins["Emerging"].append(app)
            elif reviews < 10000:
                maturity_bins["Growing"].append(app)
            elif reviews < 100000:
                maturity_bins["Established"].append(app)
            else:
                maturity_bins["Dominant"].append(app)

        session.close()

        # Build DataFrame
        rows = []
        for stage, apps in maturity_bins.items():
            if apps:
                avg_rating = sum(a.rating or 0.0 for a in apps) / len(apps)
                rows.append({
                    "stage": stage,
                    "count": len(apps),
                    "avg_rating": avg_rating
                })

        return pd.DataFrame(rows)
    except Exception as e:
        logger.error("Error fetching market maturity: %s", e)
        return pd.DataFrame()


def main():
    """Main page content"""

    # Sidebar options
    with st.sidebar:
        st.markdown("### 🔍 Analysis Options")

        analysis_type = st.selectbox(
            "Select Analysis",
            [
                "Category Trends",
                "Market Maturity",
                "Up-and-Coming Apps",
                "Growth Metrics"
            ]
        )

        st.markdown("---")
        if st.button("🔄 Clear Cache & Refresh", use_container_width=True):
            st.cache_data.clear()
            st.success("✅ Cache cleared")
            st.rerun()

    # Analysis based on selection
    if analysis_type == "Category Trends":
        show_category_trends()
    elif analysis_type == "Market Maturity":
        show_market_maturity()
    elif analysis_type == "Up-and-Coming Apps":
        show_up_and_coming()
    else:
        show_growth_metrics()


def show_category_trends():
    """Display category trend analysis"""
    st.subheader("📊 Category Trends Analysis")

    df = get_category_analysis()

    if df.empty:
        st.warning("⚠️ No category data available.")
        return

    # Sort by app count
    df = safe_sort_values(df, "app_count", ascending=False)

    # Tabs
    tab1, tab2, tab3 = st.tabs(["Overview", "Earnings Analysis", "Quality Metrics"])

    with tab1:
        st.markdown("### Category Overview")

        # Summary table
        display_df = df.copy()
        display_df.columns = [
            "Category", "App Count", "Avg Rating", "Avg Reviews",
            "Total Earnings", "Avg Earnings"
        ]
        display_df["Avg Rating"] = display_df["Avg Rating"].apply(lambda x: f"{x:.1f}⭐")
        display_df["Avg Reviews"] = display_df["Avg Reviews"].apply(lambda x: f"{x:,.0f}")
        display_df["Total Earnings"] = display_df["Total Earnings"].apply(
            lambda x: DataFormatter.format_currency(x)
        )
        display_df["Avg Earnings"] = display_df["Avg Earnings"].apply(
            lambda x: DataFormatter.format_currency(x)
        )

        st.dataframe(display_df, use_container_width=True)

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            fig_apps = px.bar(
                df.nlargest(10, "app_count"),
                x="category",
                y="app_count",
                title="Top 10 Categories by App Count",
                labels={"app_count": "Number of Apps", "category": "Category"},
                color="app_count",
                color_continuous_scale="Blues"
            )
            fig_apps.update_layout(height=400)
            st.plotly_chart(fig_apps, use_container_width=True)

        with col2:
            fig_rating = px.bar(
                df.nlargest(10, "avg_rating"),
                x="category",
                y="avg_rating",
                title="Top 10 Categories by Average Rating",
                labels={"avg_rating": "Avg Rating", "category": "Category"},
                color="avg_rating",
                color_continuous_scale="Greens"
            )
            fig_rating.update_layout(height=400)
            st.plotly_chart(fig_rating, use_container_width=True)

    with tab2:
        st.markdown("### Earnings by Category")

        col1, col2 = st.columns(2)

        with col1:
            fig_total = px.pie(
                df.nlargest(10, "total_earnings"),
                values="total_earnings",
                names="category",
                title="Top 10 Categories by Total Revenue",
                hole=0.3
            )
            st.plotly_chart(fig_total, use_container_width=True)

        with col2:
            fig_avg = px.bar(
                df.nlargest(10, "avg_earnings"),
                x="category",
                y="avg_earnings",
                title="Top 10 Categories by Average Revenue",
                labels={"avg_earnings": "Avg Annual Revenue", "category": "Category"},
                color="avg_earnings",
                color_continuous_scale="Purples"
            )
            fig_avg.update_layout(height=400)
            st.plotly_chart(fig_avg, use_container_width=True)

    with tab3:
        st.markdown("### Quality & Saturation Metrics")

        # Scatter: App count vs Avg rating
        fig_scatter = px.scatter(
            df,
            x="app_count",
            y="avg_rating",
            size="total_earnings",
            color="avg_reviews",
            hover_name="category",
            labels={
                "app_count": "Number of Apps (Market Size)",
                "avg_rating": "Average Rating",
                "avg_reviews": "Avg Reviews per App"
            },
            title="Category Market Size vs Quality",
            color_continuous_scale="Viridis"
        )
        fig_scatter.update_layout(height=500)
        st.plotly_chart(fig_scatter, use_container_width=True)


def show_market_maturity():
    """Display market maturity analysis"""
    st.subheader("📊 App Market Maturity Stages")

    df = get_market_maturity()

    if df.empty:
        st.warning("⚠️ No maturity data available.")
        return

    # Display as stages
    col1, col2, col3, col4 = st.columns(4)

    stages_info = {
        "Emerging": ("🌱", "col1", "<1K reviews"),
        "Growing": ("📈", "col2", "1K-10K reviews"),
        "Established": ("⭐", "col3", "10K-100K reviews"),
        "Dominant": ("👑", "col4", ">100K reviews")
    }

    for stage_name, (emoji, col, reviews) in stages_info.items():
        stage_data = df[df["stage"] == stage_name]

        if not stage_data.empty:
            count = stage_data["count"].values[0]
            rating = stage_data["avg_rating"].values[0]

            col_obj = eval(col)
            with col_obj:
                st.metric(
                    f"{emoji} {stage_name}",
                    f"{count} apps",
                    f"Avg {rating:.1f}⭐"
                )

    st.markdown("---")

    # Visualization
    col1, col2 = st.columns(2)

    with col1:
        fig_funnel = px.bar(
            df,
            x="stage",
            y="count",
            title="App Distribution by Market Maturity",
            labels={"count": "Number of Apps", "stage": "Maturity Stage"},
            color="count",
            color_continuous_scale="RdYlGn_r"
        )
        st.plotly_chart(fig_funnel, use_container_width=True)

    with col2:
        fig_quality = px.bar(
            df,
            x="stage",
            y="avg_rating",
            title="Average Quality by Maturity Stage",
            labels={"avg_rating": "Average Rating", "stage": "Maturity Stage"},
            color="avg_rating",
            color_continuous_scale="Greens"
        )
        st.plotly_chart(fig_quality, use_container_width=True)

    st.info(
        "💡 **Market Maturity Stages**:\n"
        "- **Emerging**: High growth potential, niche audiences, low competition\n"
        "- **Growing**: Rapid expansion, improving quality, increasing monetization\n"
        "- **Established**: Stable, proven business model, high barrier to entry\n"
        "- **Dominant**: Market leaders, highest quality, highest earnings"
    )


def show_up_and_coming():
    """Display up-and-coming apps"""
    st.subheader("🚀 Up-and-Coming Apps")
    st.markdown("High-potential apps with 5K-50K reviews and 3.5+ rating")

    df = get_up_and_coming_apps()

    if df.empty:
        st.warning("⚠️ No up-and-coming apps found.")
        return

    # Sort by rating
    df = df.sort_values("rating", ascending=False)

    # Display table
    col1, col2 = st.columns([2, 1])

    with col1:
        display_df = df.head(15).copy()
        display_df.columns = ["App", "Category", "Rating", "Reviews", "Annual Revenue", "Popularity"]
        display_df["Rating"] = display_df["Rating"].apply(lambda x: f"{x:.1f}⭐")
        display_df["Reviews"] = display_df["Reviews"].apply(lambda x: f"{x:,.0f}")
        display_df["Annual Revenue"] = display_df["Annual Revenue"].apply(
            lambda x: DataFormatter.format_currency(x)
        )
        display_df["Popularity"] = display_df["Popularity"].apply(lambda x: f"{x:.0f}/100")

        st.dataframe(display_df, use_container_width=True)

    with col2:
        st.metric("Total Identified", len(df), "apps with growth potential")
        st.metric("Avg Rating", f"{df['rating'].mean():.2f}⭐")
        st.metric("Avg Reviews", f"{df['reviews'].mean():,.0f}")

    # Charts
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        fig_cat = df["category"].value_counts().head(10)
        fig = px.bar(
            x=fig_cat.index,
            y=fig_cat.values,
            title="Up-and-Coming Apps by Category",
            labels={"x": "Category", "y": "Count"},
            color_discrete_sequence=["#00CC96"]
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig_scatter = px.scatter(
            df,
            x="reviews",
            y="popularity_index",
            color="rating",
            size="annual_earnings",
            hover_name="name",
            title="Growth Potential: Reviews vs Popularity",
            labels={
                "reviews": "Review Count",
                "popularity_index": "Popularity Index",
                "rating": "Rating"
            },
            color_continuous_scale="Viridis"
        )
        fig_scatter.update_layout(height=400)
        st.plotly_chart(fig_scatter, use_container_width=True)


def show_growth_metrics():
    """Display growth metrics over time"""
    st.subheader("📈 Market Growth Metrics")

    session = DatabaseConfig.get_session()
    sim_rows = simulate_all_categories(session)
    session.close()
    ok_sims = [r for r in sim_rows if r.get("status") == "ok"]
    if ok_sims:
        st.markdown("#### Category forecast (30-day Monte Carlo)")
        sim_df = pd.DataFrame([
            {
                "Category": r["category"],
                "Median %": r["median_growth_pct"],
                "P5": r["percentile_5"],
                "P95": r["percentile_95"],
            }
            for r in sorted(ok_sims, key=lambda x: x["median_growth_pct"], reverse=True)[:10]
        ])
        st.dataframe(sim_df, use_container_width=True)

    df = get_daily_metrics_history()

    if df.empty:
        st.warning("⚠️ No historical metrics available.")
        return

    # Convert date
    df["date"] = pd.to_datetime(df["date"])

    # Date range selector
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", df["date"].min())
    with col2:
        end_date = st.date_input("End Date", df["date"].max())

    # Filter
    df_filtered = df[
        (df["date"].dt.date >= start_date) &
        (df["date"].dt.date <= end_date)
    ]

    if df_filtered.empty:
        st.warning("⚠️ No data for selected date range.")
        return

    # Charts
    col1, col2 = st.columns(2)

    with col1:
        fig_apps = px.line(
            df_filtered,
            x="date",
            y="total_apps",
            title="Total Apps Tracked Over Time",
            labels={"total_apps": "Total Apps", "date": "Date"},
            markers=True
        )
        fig_apps.update_layout(height=400)
        st.plotly_chart(fig_apps, use_container_width=True)

    with col2:
        fig_rating = px.line(
            df_filtered,
            x="date",
            y="avg_rating",
            title="Average Rating Trend",
            labels={"avg_rating": "Average Rating", "date": "Date"},
            markers=True,
            line_shape="spline"
        )
        fig_rating.update_layout(height=400)
        st.plotly_chart(fig_rating, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        fig_new = px.bar(
            df_filtered,
            x="date",
            y="new_apps",
            title="New Apps Discovered Daily",
            labels={"new_apps": "New Apps", "date": "Date"}
        )
        fig_new.update_layout(height=400)
        st.plotly_chart(fig_new, use_container_width=True)

    with col2:
        fig_dl = px.line(
            df_filtered,
            x="date",
            y="est_downloads",
            title="Estimated Total Downloads",
            labels={"est_downloads": "Downloads", "date": "Date"},
            markers=True
        )
        fig_dl.update_layout(height=400)
        st.plotly_chart(fig_dl, use_container_width=True)

    # Key metrics
    st.markdown("---")
    st.subheader("Period Summary")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        growth = (df_filtered["total_apps"].iloc[-1] - df_filtered["total_apps"].iloc[0])
        st.metric("Apps Growth", f"+{growth:,.0f}", "during period")

    with col2:
        total_new = df_filtered["new_apps"].sum()
        st.metric("Total New Apps", f"{total_new:,.0f}", "discovered")

    with col3:
        rating_change = (df_filtered["avg_rating"].iloc[-1] - df_filtered["avg_rating"].iloc[0])
        st.metric("Rating Change", f"{rating_change:+.2f}", "points")

    with col4:
        final_downloads = df_filtered["est_downloads"].iloc[-1]
        st.metric("Est. Downloads", DataFormatter.format_large_number(int(final_downloads)))


main()
