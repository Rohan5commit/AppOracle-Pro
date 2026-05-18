"""
Top Apps Page - AppOracle Pro

Displays top 10 apps by popularity and earnings with interactive Plotly charts.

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
from utils import EarningsEstimator, MetricsCalculator, DataFormatter, safe_sort_values
from models import App

st.set_page_config(
    page_title="Top Apps - AppOracle Pro",
    page_icon="🏆",
    layout="wide"
)

from app.auth_gate import ensure_authenticated
ensure_authenticated()

st.title("🏆 Top Apps")
st.markdown("#### Discover the most popular and highest-earning apps")

# ===========================
# Caching Functions
# ===========================

@st.cache_data(ttl=3600)
def get_top_apps_detailed(limit: int = 20) -> pd.DataFrame:
    """Get detailed app data with earnings (cached for 1 hour)"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).order_by(App.rating.desc()).limit(limit * 2).all()

        data = []
        for app in apps:
            earnings = EarningsEstimator.estimate_annual_earnings(
                review_count=app.review_count or 0,
                rating=app.rating or 0.0,
                category=app.category or "Unknown"
            )
            pop_index = MetricsCalculator.calculate_popularity_index(
                rating=app.rating or 0.0,
                review_count=app.review_count or 0,
                rank=app.current_rank
            )
            data.append({
                "id": app.id,
                "name": app.name,
                "category": app.category or "Unknown",
                "rating": app.rating,
                "reviews": app.review_count,
                "annual_earnings": earnings["annual_earnings"],
                "est_downloads": earnings["estimated_downloads"],
                "confidence": earnings["confidence"],
                "popularity_index": pop_index,
                "developer": app.developer or "Unknown"
            })

        session.close()
        return pd.DataFrame(data)
    except Exception as e:
        logger.error("Error fetching apps: %s", e)
        return pd.DataFrame()


def main():
    """Main page content"""

    # Sidebar filters
    with st.sidebar:
        st.markdown("### 🔍 Filters")

        category_filter = st.multiselect(
            "Select Categories",
            options=["All Categories", "Games", "Productivity", "Entertainment", "Social", "Education"],
            default=["All Categories"],
            help="Filter apps by category"
        )

        min_reviews = st.number_input(
            "Minimum Reviews",
            min_value=0,
            value=1000,
            step=100,
            help="Show only apps with this many reviews"
        )

        sort_by = st.selectbox(
            "Sort By",
            ["Rating", "Earnings", "Popularity Index", "Reviews Count"],
            help="How to order the results"
        )

        st.markdown("---")
        if st.button("🔄 Clear Cache & Refresh", use_container_width=True):
            st.cache_data.clear()
            st.success("✅ Cache cleared")
            st.rerun()

    # Get data
    df = get_top_apps_detailed(limit=50)

    if df.empty:
        st.warning("⚠️ No data available. Run the pipeline from Settings to fetch apps.")
        return

    # Filter by reviews
    df = df[df["reviews"] >= min_reviews]

    if df.empty:
        st.warning(f"⚠️ No apps found with minimum {min_reviews} reviews.")
        return

    # Filter by category if not "All Categories"
    if "All Categories" not in category_filter and category_filter:
        df = df[df["category"].isin(category_filter)]

    # Sort
    if sort_by == "Rating":
        df = df.sort_values("rating", ascending=False)
    elif sort_by == "Earnings":
        df = df.sort_values("annual_earnings", ascending=False)
    elif sort_by == "Popularity Index":
        df = df.sort_values("popularity_index", ascending=False)
    else:  # Reviews Count
        df = df.sort_values("reviews", ascending=False)

    # Tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(
        ["📊 Overview", "💰 Earnings", "⭐ Ratings", "📈 Trends"]
    )

    # Tab 1: Overview Table
    with tab1:
        st.subheader("Top Apps Overview")

        top_10 = df.head(10).copy()

        # Display table
        display_df = top_10[[
            "name", "category", "rating", "reviews",
            "popularity_index", "annual_earnings", "confidence"
        ]].copy()

        display_df.columns = [
            "App", "Category", "Rating", "Reviews",
            "Popularity", "Annual Revenue", "Confidence"
        ]

        # Format columns for display
        display_df["Rating"] = display_df["Rating"].apply(lambda x: f"{x:.1f}⭐")
        display_df["Reviews"] = display_df["Reviews"].apply(lambda x: f"{x:,.0f}")
        display_df["Popularity"] = display_df["Popularity"].apply(lambda x: f"{x:.1f}/100")
        display_df["Annual Revenue"] = display_df["Annual Revenue"].apply(
            lambda x: DataFormatter.format_currency(x)
        )

        st.dataframe(display_df, use_container_width=True)

        st.markdown("---")

        # Key metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Total Apps Analyzed",
                len(df),
                help="Apps matching current filters"
            )

        with col2:
            avg_rating = df["rating"].mean()
            st.metric(
                "Avg Rating",
                f"{avg_rating:.2f}⭐",
                help="Average rating across apps"
            )

        with col3:
            top_earner = df["annual_earnings"].max()
            st.metric(
                "Top Earner",
                DataFormatter.format_currency(top_earner),
                help="Highest estimated earnings"
            )

        with col4:
            total_downloads = df["est_downloads"].sum()
            st.metric(
                "Total Downloads",
                DataFormatter.format_large_number(int(total_downloads)),
                help="Estimated total downloads"
            )

    # Tab 2: Earnings Analysis
    with tab2:
        st.subheader("💰 Earnings Analysis")

        top_earners = df.nlargest(10, "annual_earnings")

        # Horizontal bar chart
        fig = px.bar(
            top_earners,
            x="annual_earnings",
            y="name",
            orientation="h",
            labels={"annual_earnings": "Annual Revenue ($)", "name": "App"},
            title="Top 10 Apps by Estimated Annual Revenue",
            color="annual_earnings",
            color_continuous_scale="Viridis"
        )
        fig.update_layout(
            yaxis={"categoryorder": "total ascending"},
            height=500,
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

        # Earnings by category
        st.markdown("---")
        st.subheader("Revenue by Category")

        cat_earnings = df.groupby("category").agg({
            "annual_earnings": "sum",
            "name": "count"
        }).reset_index()
        cat_earnings.columns = ["Category", "Total Revenue", "App Count"]
        cat_earnings = cat_earnings.sort_values("Total Revenue", ascending=False)

        fig_cat = px.bar(
            cat_earnings,
            x="Category",
            y="Total Revenue",
            color="Total Revenue",
            title="Total Estimated Revenue by Category",
            color_continuous_scale="Blues",
            labels={"Total Revenue": "Revenue ($)", "Category": "Category"}
        )
        fig_cat.update_layout(height=400)
        st.plotly_chart(fig_cat, use_container_width=True)

    # Tab 3: Rating Analysis
    with tab3:
        st.subheader("⭐ Rating Analysis")

        # Scatter plot: Reviews vs Rating
        fig_scatter = px.scatter(
            df.head(20),
            x="reviews",
            y="rating",
            size="annual_earnings",
            color="popularity_index",
            hover_name="name",
            labels={
                "reviews": "Review Count",
                "rating": "Rating (0-5)",
                "popularity_index": "Popularity Index"
            },
            title="Apps: Reviews vs Rating (size = earnings, color = popularity)",
            color_continuous_scale="Viridis"
        )
        fig_scatter.update_layout(height=500)
        st.plotly_chart(fig_scatter, use_container_width=True)

        # Distribution chart
        st.markdown("---")
        st.subheader("Rating Distribution")

        fig_hist = px.histogram(
            df,
            x="rating",
            nbins=20,
            title="Distribution of App Ratings",
            labels={"rating": "Rating", "count": "Number of Apps"},
            color_discrete_sequence=["#636EFA"]
        )
        fig_hist.update_layout(height=400)
        st.plotly_chart(fig_hist, use_container_width=True)

    # Tab 4: Trends & Insights
    with tab4:
        st.subheader("📈 Trends & Insights")

        # Category breakdown
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Category Distribution")
            cat_counts = df["category"].value_counts()
            fig_pie = px.pie(
                values=cat_counts.values,
                names=cat_counts.index,
                title="Apps by Category",
                hole=0.4
            )
            fig_pie.update_layout(height=400)
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            st.markdown("### Confidence Distribution")
            confidence_counts = df["confidence"].value_counts()
            fig_conf = px.bar(
                x=confidence_counts.index,
                y=confidence_counts.values,
                labels={"x": "Confidence Level", "y": "Count"},
                title="Estimate Confidence Levels",
                color_discrete_sequence=["#00CC96"]
            )
            fig_conf.update_layout(height=400)
            st.plotly_chart(fig_conf, use_container_width=True)

        st.markdown("---")
        st.subheader("💡 Key Insights")

        # Calculate insights
        high_rating_apps = df[df["rating"] >= 4.5]
        growth_potential = df[df["reviews"] < 10000]
        top_category = df["category"].value_counts().idxmax()

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "High-Quality Apps",
                len(high_rating_apps),
                f"{len(high_rating_apps)/len(df)*100:.1f}% of total",
                help="Apps with 4.5+ rating"
            )

        with col2:
            st.metric(
                "Growth Potential",
                len(growth_potential),
                f"{len(growth_potential)/len(df)*100:.1f}% of total",
                help="Apps with <10K reviews"
            )

        with col3:
            st.metric(
                "Top Category",
                top_category,
                f"{len(df[df['category']==top_category])} apps",
                help="Most common app category"
            )

        st.markdown("---")
        st.info(
            "💡 **Tip**: Hover over charts for more details. "
            "Use sidebar filters to explore different segments of the app market."
        )


main()
