"""
Analytics Page - AppOracle Pro

Advanced analytics and detailed metrics analysis.

References: data/pipeline.py, utils.py, models.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
import logging

logger = logging.getLogger(__name__)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from data.pipeline import DatabaseConfig
from utils import EarningsEstimator, MetricsCalculator, DataFormatter
from models import App

st.set_page_config(
    page_title="Analytics - AppOracle Pro",
    page_icon="🔍",
    layout="wide"
)

from app.auth_gate import ensure_authenticated
ensure_authenticated()

st.title("🔍 Advanced Analytics")
st.markdown("#### Detailed metrics analysis and business intelligence")

# ===========================
# Caching Functions
# ===========================

@st.cache_data(ttl=3600)
def get_all_apps_with_metrics() -> pd.DataFrame:
    """Get all apps with calculated metrics"""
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
            pop_index = MetricsCalculator.calculate_popularity_index(
                rating=app.rating or 0.0,
                review_count=app.review_count or 0,
                rank=app.current_rank
            )

            data.append({
                "name": app.name,
                "category": app.category or "Unknown",
                "developer": app.developer or "Unknown",
                "rating": app.rating or 0.0,
                "reviews": app.review_count or 0,
                "rank": app.current_rank or 0,
                "annual_earnings": earnings["annual_earnings"],
                "est_downloads": earnings["estimated_downloads"],
                "popularity_index": pop_index,
                "rating_multiplier": earnings["rating_multiplier"],
                "saturation_multiplier": earnings["saturation_multiplier"]
            })

        session.close()
        return pd.DataFrame(data)
    except Exception as e:
        logger.error("Error fetching analytics data: %s", e)
        return pd.DataFrame()


def main():
    """Main analytics page"""

    with st.sidebar:
        st.markdown("### 🎯 Analysis Options")
        analysis = st.selectbox(
            "Select Analysis",
            [
                "Earnings Distribution",
                "Rating Impact Analysis",
                "Market Concentration",
                "Developer Portfolio",
                "Category Performance"
            ]
        )

        st.markdown("---")
        if st.button("🔄 Clear Cache", use_container_width=True):
            st.cache_data.clear()
            st.success("✅ Cache cleared")
            st.rerun()

    df = get_all_apps_with_metrics()

    if df.empty:
        st.warning("⚠️ No data available.")
        return

    # Route to analysis
    if analysis == "Earnings Distribution":
        show_earnings_distribution(df)
    elif analysis == "Rating Impact Analysis":
        show_rating_impact(df)
    elif analysis == "Market Concentration":
        show_market_concentration(df)
    elif analysis == "Developer Portfolio":
        show_developer_analysis(df)
    else:
        show_category_performance(df)


def show_earnings_distribution(df: pd.DataFrame):
    """Earnings distribution analysis"""
    st.subheader("💰 Earnings Distribution Analysis")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Apps", len(df))
    with col2:
        st.metric(
            "Total Revenue",
            DataFormatter.format_currency(df["annual_earnings"].sum())
        )
    with col3:
        st.metric(
            "Avg Revenue",
            DataFormatter.format_currency(df["annual_earnings"].mean())
        )

    st.markdown("---")

    col1, col2 = st.columns(2)

    # Distribution histogram
    with col1:
        fig_hist = px.histogram(
            df,
            x="annual_earnings",
            nbins=30,
            title="Revenue Distribution",
            labels={"annual_earnings": "Annual Revenue ($)"},
            color_discrete_sequence=["#636EFA"]
        )
        fig_hist.update_xaxes(type="log")
        fig_hist.update_layout(height=400)
        st.plotly_chart(fig_hist, use_container_width=True)

    # Revenue by category
    with col2:
        cat_revenue = df.groupby("category")["annual_earnings"].sum().sort_values(ascending=False).head(10)
        fig_cat = px.bar(
            x=cat_revenue.values,
            y=cat_revenue.index,
            orientation="h",
            title="Top 10 Categories by Total Revenue",
            labels={"x": "Revenue ($)", "y": "Category"},
            color=cat_revenue.values,
            color_continuous_scale="Viridis"
        )
        fig_cat.update_layout(height=400, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_cat, use_container_width=True)

    st.markdown("---")
    st.subheader("Revenue Segments")

    # Create segments
    df["revenue_segment"] = pd.cut(
        df["annual_earnings"],
        bins=[0, 10000, 50000, 100000, 500000, float('inf')],
        labels=["<$10K", "$10K-$50K", "$50K-$100K", "$100K-$500K", ">$500K"]
    )

    segment_counts = df["revenue_segment"].value_counts().sort_index()

    fig_seg = px.pie(
        values=segment_counts.values,
        names=segment_counts.index,
        title="Apps by Revenue Segment",
        hole=0.4
    )
    st.plotly_chart(fig_seg, use_container_width=True)


def show_rating_impact(df: pd.DataFrame):
    """Rating impact on earnings"""
    st.subheader("⭐ Rating Impact Analysis")

    col1, col2 = st.columns(2)

    with col1:
        fig_scatter = px.scatter(
            df.sample(min(100, len(df))),
            x="rating",
            y="annual_earnings",
            size="reviews",
            color="popularity_index",
            hover_name="name",
            title="Rating vs Annual Earnings",
            labels={
                "rating": "Rating (0-5)",
                "annual_earnings": "Annual Revenue ($)",
                "popularity_index": "Popularity"
            },
            color_continuous_scale="Viridis"
        )
        fig_scatter.update_layout(height=500)
        st.plotly_chart(fig_scatter, use_container_width=True)

    with col2:
        # Correlation analysis
        st.markdown("### Rating Impact Summary")

        rating_bins = pd.cut(df["rating"], bins=[0, 2, 3, 4, 4.5, 5])
        rating_earnings = df.groupby(rating_bins)["annual_earnings"].agg(["mean", "count"])

        fig_bar = px.bar(
            x=[f"{int(b.left)}-{int(b.right)}" for b in rating_earnings.index],
            y=rating_earnings["mean"],
            title="Average Revenue by Rating Range",
            labels={"x": "Rating Range", "y": "Avg Revenue ($)"},
            color=rating_earnings["mean"],
            color_continuous_scale="Greens"
        )
        fig_bar.update_layout(height=400)
        st.plotly_chart(fig_bar, use_container_width=True)

    # Correlation calculation
    correlation = df["rating"].corr(df["annual_earnings"])
    st.info(f"📊 **Correlation**: Rating-Earnings correlation = {correlation:.3f}")


def show_market_concentration(df: pd.DataFrame):
    """Market concentration analysis"""
    st.subheader("📊 Market Concentration Analysis")

    # Calculate Gini coefficient
    total_earnings = df["annual_earnings"].sum()
    if total_earnings <= 0:
        st.warning("Not enough earnings data for market concentration analysis.")
        return
    df_sorted = df.sort_values("annual_earnings")
    df_sorted["cumsum"] = df_sorted["annual_earnings"].cumsum() / total_earnings
    df_sorted["cum_count"] = range(1, len(df_sorted) + 1)
    df_sorted["cum_count_pct"] = df_sorted["cum_count"] / len(df_sorted)

    col1, col2 = st.columns(2)

    with col1:
        fig_lorenz = px.line(
            df_sorted,
            x="cum_count_pct",
            y="cumsum",
            title="Lorenz Curve - Market Concentration",
            labels={"cum_count_pct": "% of Apps", "cumsum": "% of Revenue"},
            markers=True
        )
        # Add equality line
        fig_lorenz.add_trace(
            go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Perfect Equality",
                      line=dict(dash="dash", color="red"))
        )
        fig_lorenz.update_layout(height=400)
        st.plotly_chart(fig_lorenz, use_container_width=True)

    with col2:
        st.markdown("### Concentration Metrics")

        # Top 10, 20, 50 apps
        top_10_pct = (df.nlargest(10, "annual_earnings")["annual_earnings"].sum() / total_earnings) * 100
        top_20_pct = (df.nlargest(20, "annual_earnings")["annual_earnings"].sum() / total_earnings) * 100
        top_50_pct = (df.nlargest(50, "annual_earnings")["annual_earnings"].sum() / total_earnings) * 100

        col1_m, col2_m = st.columns(2)
        with col1_m:
            st.metric("Top 10 Apps", f"{top_10_pct:.1f}%", "of total revenue")
            st.metric("Top 20 Apps", f"{top_20_pct:.1f}%", "of total revenue")
        with col2_m:
            st.metric("Top 50 Apps", f"{top_50_pct:.1f}%", "of total revenue")

        st.markdown("---")
        st.info(
            "💡 **Market Concentration**: Shows how concentrated earnings are "
            "among top apps. Higher concentration means more unequal distribution."
        )


def show_developer_analysis(df: pd.DataFrame):
    """Developer portfolio analysis"""
    st.subheader("🏢 Developer Portfolio Analysis")

    # Top developers by number of apps
    dev_counts = df["developer"].value_counts().head(20)

    col1, col2 = st.columns(2)

    with col1:
        fig_devs = px.bar(
            x=dev_counts.values,
            y=dev_counts.index,
            orientation="h",
            title="Top 20 Developers by App Count",
            labels={"x": "Number of Apps", "y": "Developer"},
            color=dev_counts.values,
            color_continuous_scale="Blues"
        )
        fig_devs.update_layout(height=500, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_devs, use_container_width=True)

    with col2:
        # Top developers by earnings
        dev_earnings = df.groupby("developer")["annual_earnings"].sum().nlargest(20)
        fig_earn = px.bar(
            x=dev_earnings.values,
            y=dev_earnings.index,
            orientation="h",
            title="Top 20 Developers by Total Revenue",
            labels={"x": "Annual Revenue ($)", "y": "Developer"},
            color=dev_earnings.values,
            color_continuous_scale="Greens"
        )
        fig_earn.update_layout(height=500, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_earn, use_container_width=True)


def show_category_performance(df: pd.DataFrame):
    """Category performance analysis"""
    st.subheader("📈 Category Performance Comparison")

    # Category stats
    cat_stats = df.groupby("category").agg({
        "name": "count",
        "rating": "mean",
        "reviews": "mean",
        "annual_earnings": ["sum", "mean"],
        "popularity_index": "mean"
    }).round(2)

    cat_stats.columns = ["App Count", "Avg Rating", "Avg Reviews", "Total Revenue", "Avg Revenue", "Avg Popularity"]
    cat_stats = cat_stats.sort_values("Total Revenue", ascending=False)

    st.dataframe(cat_stats, use_container_width=True)

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        fig_rating = px.bar(
            cat_stats.reset_index(),
            x="category",
            y="Avg Rating",
            title="Average Rating by Category",
            color="Avg Rating",
            color_continuous_scale="RdYlGn"
        )
        fig_rating.update_layout(height=400)
        st.plotly_chart(fig_rating, use_container_width=True)

    with col2:
        fig_pop = px.bar(
            cat_stats.reset_index(),
            x="category",
            y="Avg Popularity",
            title="Average Popularity by Category",
            color="Avg Popularity",
            color_continuous_scale="Viridis"
        )
        fig_pop.update_layout(height=400)
        st.plotly_chart(fig_pop, use_container_width=True)


main()
