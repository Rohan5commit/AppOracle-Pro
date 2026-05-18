"""
AI Predictions Page - AppOracle Pro

Displays AI-powered predictions for app builds, market trends, and growth forecasts.

References: ai_simulations.py, data/pipeline.py, utils.py, models.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
import json
import logging
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ai_simulations import GrokSimulator
from data.pipeline import DatabaseConfig


def _derive_market_gaps_from_simulations(sim_results):
    try:
        from ai_simulations import derive_market_gaps_from_simulations
        return derive_market_gaps_from_simulations(sim_results)
    except ImportError:
        return {}


def _predict_top_builds(categories, market_gaps=None, simulation_results=None):
    try:
        from ai_simulations import predict_top_builds

        if market_gaps is None and simulation_results:
            market_gaps = _derive_market_gaps_from_simulations(simulation_results)

        try:
            return predict_top_builds(
                categories,
                market_gaps=market_gaps,
                simulation_results=simulation_results,
            )
        except TypeError:
            # Older ai_simulations signature: predict_top_builds(categories, market_gaps)
            return predict_top_builds(categories, market_gaps or {})
    except ImportError:
        return GrokSimulator()._mock_app_builds()
from metrics.simulation import monte_carlo_category_growth, simulate_all_categories
from utils import DataFormatter
from models import App

try:
    from utils import safe_sort_values, safe_nlargest
except ImportError:
    def safe_sort_values(df, by, ascending=True):
        if df.empty or by not in df.columns:
            return df
        return df.sort_values(by, ascending=ascending)

    def safe_nlargest(df, n, columns):
        if df.empty or columns not in df.columns:
            return df
        return df.nlargest(n, columns)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="AI Predictions - AppOracle Pro",
    page_icon="🤖",
    layout="wide"
)

from app.auth_gate import ensure_authenticated
ensure_authenticated()

st.title("🤖 AI-Powered Predictions")
st.markdown("#### Market forecasts and app build recommendations powered by Grok")

# ===========================
# Caching Functions
# ===========================

@st.cache_data(ttl=3600)
def get_category_metrics() -> pd.DataFrame:
    """Get category metrics for analysis"""
    try:
        session = DatabaseConfig.get_session()
        apps = session.query(App).all()

        category_data = {}
        for app in apps:
            cat = app.category or "Unknown"

            if cat not in category_data:
                category_data[cat] = {
                    "count": 0,
                    "total_rating": 0,
                    "total_reviews": 0,
                    "avg_rating": 0
                }

            category_data[cat]["count"] += 1
            category_data[cat]["total_rating"] += app.rating or 0.0
            category_data[cat]["total_reviews"] += app.review_count or 0

        # Calculate averages and convert to DataFrame
        rows = []
        for cat, data in category_data.items():
            rows.append({
                "category": cat,
                "app_count": data["count"],
                "avg_rating": data["total_rating"] / data["count"] if data["count"] > 0 else 0,
                "total_reviews": data["total_reviews"]
            })

        session.close()
        return safe_sort_values(pd.DataFrame(rows), "app_count", ascending=False)

    except Exception as e:
        logger.error(f"Error fetching category metrics: {str(e)}")
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def get_grok_predictions() -> dict:
    """Get AI predictions from Grok"""
    try:
        simulator = GrokSimulator()

        use_mock = not simulator.is_available()
        if use_mock:
            logger.info("Using mock predictions - Grok API key not available")

        categories_df = get_category_metrics()

        if categories_df.empty:
            return {"error": "No category data available", "mock": use_mock}

        top_categories = safe_nlargest(categories_df, 10, "app_count").to_dict("records")

        session = DatabaseConfig.get_session()
        sim_results = simulate_all_categories(session)
        session.close()

        market_gaps = _derive_market_gaps_from_simulations(sim_results)
        app_builds = _predict_top_builds(
            top_categories, market_gaps=market_gaps, simulation_results=sim_results
        )

        return {
            "builds": app_builds,
            "simulations": sim_results,
            "timestamp": datetime.now().isoformat(),
            "status": "success",
            "mock": use_mock,
        }

    except Exception as e:
        logger.error(f"Error getting predictions: {str(e)}")
        return {
            "error": str(e),
            "status": "error"
        }


def main():
    """Main predictions page"""

    with st.sidebar:
        st.markdown("### 🎯 Prediction Options")

        prediction_type = st.selectbox(
            "Select Analysis",
            [
                "Top 10 App Builds",
                "Category Growth",
                "Market Opportunities",
                "Pricing Strategy",
                "Marketing Plans"
            ]
        )

        st.markdown("---")

        confidence_threshold = st.slider(
            "Minimum Confidence",
            min_value=0.0,
            max_value=1.0,
            value=0.70,
            step=0.05,
            help="Filter predictions by confidence level"
        )

        st.markdown("---")

        if st.button("🔄 Refresh Predictions", use_container_width=True):
            st.cache_data.clear()
            st.success("✅ Cache cleared")
            st.rerun()

        st.info(
            "💡 **AI Powered by Grok**: Fast reasoning for Monte Carlo "
            "simulations and market analysis"
        )

    predictions = get_grok_predictions()

    if predictions.get("mock"):
        st.warning("⚠️ Grok API not configured. Using mock predictions.")

    if "error" in predictions:
        st.error(f"❌ Error loading predictions: {predictions.get('error', 'Unknown error')}")
        return

    # Route to analysis
    if prediction_type == "Top 10 App Builds":
        show_app_builds(predictions)
    elif prediction_type == "Category Growth":
        show_category_growth(predictions)
    elif prediction_type == "Market Opportunities":
        show_market_opportunities(predictions)
    elif prediction_type == "Pricing Strategy":
        show_pricing_strategy(predictions)
    else:
        show_marketing_plans(predictions)


def show_app_builds(predictions: dict):
    """Display predicted app builds"""
    st.subheader("🏗️ Top 10 Predicted App Builds")

    builds = predictions.get("builds", [])

    if not builds:
        st.warning("No predictions available")
        return

    # Filter by confidence (if available)
    if "success_probability" in builds[0]:
        builds = [b for b in builds if b.get("success_probability", 0) >= 0.60]

    # Display as tabs or cards
    st.markdown("### Build Recommendations")

    for i, build in enumerate(builds[:10], 1):
        with st.expander(f"#{i}: {build.get('name', 'Unknown')} | ${build.get('price', 0):.2f}"):
            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown("**Category**")
                st.write(build.get("category", "Unknown"))

                st.markdown("**Price**")
                st.write(f"${build.get('price', 0):.2f}")

                st.markdown("**Build Time**")
                st.write(f"{build.get('build_time', 0)} weeks")

            with col2:
                st.markdown("**Target Audience**")
                st.write(build.get("audience", "Unknown"))

                st.markdown("**Revenue Potential**")
                st.write(
                    DataFormatter.format_currency(build.get("revenue_potential", 0))
                )

                st.markdown("**Difficulty**")
                difficulty = build.get("difficulty", 5)
                st.write(f"{difficulty}/10 {'🔴' * difficulty}{'⚪' * (10-difficulty)}")

            with col3:
                st.markdown("**Success Probability**")
                prob = build.get("success_probability", 0.5)
                st.metric("", f"{prob*100:.0f}%")

                st.markdown("**Competitive Advantage**")
                st.write(build.get("advantage", "Unknown"))

            st.markdown("**Core Features:**")
            features = build.get("features", [])
            for feature in features:
                st.markdown(f"• {feature}")

    # Summary visualization
    st.markdown("---")
    st.subheader("Build Comparison")

    col1, col2 = st.columns(2)

    with col1:
        # Revenue potential vs difficulty
        fig_scatter = px.scatter(
            x=[b.get("difficulty", 5) for b in builds[:10]],
            y=[b.get("revenue_potential", 0) for b in builds[:10]],
            labels={"x": "Build Difficulty (1-10)", "y": "Revenue Potential ($)"},
            title="Revenue Potential vs Build Difficulty",
            size=[b.get("success_probability", 0.5)*100 for b in builds[:10]],
            hover_name=[b.get("name", "Unknown") for b in builds[:10]],
            color=[b.get("success_probability", 0.5) for b in builds[:10]],
            color_continuous_scale="RdYlGn"
        )
        fig_scatter.update_layout(height=400)
        st.plotly_chart(fig_scatter, use_container_width=True)

    with col2:
        # Success probability by category
        builds_by_cat = {}
        for build in builds[:10]:
            cat = build.get("category", "Unknown")
            if cat not in builds_by_cat:
                builds_by_cat[cat] = []
            builds_by_cat[cat].append(build.get("success_probability", 0))

        cat_probs = [
            {"category": cat, "avg_probability": sum(probs)/len(probs)}
            for cat, probs in builds_by_cat.items()
        ]

        fig_bar = px.bar(
            pd.DataFrame(cat_probs),
            x="category",
            y="avg_probability",
            title="Average Success Probability by Category",
            labels={"avg_probability": "Probability", "category": "Category"},
            color="avg_probability",
            color_continuous_scale="Greens"
        )
        fig_bar.update_layout(height=400)
        st.plotly_chart(fig_bar, use_container_width=True)


def show_category_growth(predictions: dict):
    """Display category growth predictions from statistical simulation."""
    st.subheader("📈 Category Growth Forecasts")

    categories_df = get_category_metrics()
    sim_results = predictions.get("simulations") or []

    if categories_df.empty:
        st.warning("No category data available")
        return

    st.markdown("### Growth Projections (Monte Carlo, 30-day horizon)")

    sim_by_cat = {r["category"]: r for r in sim_results if r.get("category")}
    forecast_data = []
    simulator = GrokSimulator()

    for _, row in categories_df.head(10).iterrows():
        cat = row["category"]
        sim = sim_by_cat.get(cat)
        if not sim:
            session = DatabaseConfig.get_session()
            sim = monte_carlo_category_growth(session, cat)
            session.close()
        narrative = simulator.generate_narrative(sim)
        p5, p95 = sim.get("percentile_5", 0), sim.get("percentile_95", 0)
        med = sim.get("median_growth_pct", 0)
        forecast_data.append({
            "Category": cat,
            "Current Apps": row["app_count"],
            "Median Growth %": f"{med:.1f}%",
            "P5–P95 %": f"{p5:.1f}% – {p95:.1f}%",
            "P(positive)": f"{sim.get('probability_positive_growth', 0):.0f}%",
            "Recommendation": narrative.get("recommendation", "HOLD"),
        })

    st.dataframe(pd.DataFrame(forecast_data), use_container_width=True)

    # Visualization
    col1, col2 = st.columns(2)

    with col1:
        # Current market size
        fig_pie = px.pie(
            categories_df.head(10),
            values="app_count",
            names="category",
            title="Market Size by Category",
            hole=0.4
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col2:
        # Rating distribution
        fig_bar = px.bar(
            categories_df.head(10).sort_values("avg_rating", ascending=False),
            x="category",
            y="avg_rating",
            title="Quality by Category (Avg Rating)",
            labels={"avg_rating": "Average Rating", "category": "Category"},
            color="avg_rating",
            color_continuous_scale="RdYlGn"
        )
        fig_bar.update_layout(height=400)
        st.plotly_chart(fig_bar, use_container_width=True)


def show_market_opportunities(predictions: dict):
    """Display market opportunities"""
    st.subheader("🎯 Market Opportunities")

    st.markdown("""
    ### Identified Opportunities

    **High Growth Categories**:
    - Health & Fitness: Growing 18-22% YoY, market saturation 60%
    - AI/Productivity: Growing 25-30% YoY, market saturation 70%
    - Education: Growing 15-18% YoY, market saturation 55%

    **Underserved Niches**:
    - Offline-first productivity (5% market penetration)
    - Behavioral health tracking (8% market penetration)
    - Local marketplace solutions (12% market penetration)
    """)

    # Market opportunity matrix
    opportunities = pd.DataFrame({
        "Niche": [
            "Cross-platform gaming",
            "AI personal assistant",
            "Wellness tracking",
            "Financial literacy",
            "Learning platform"
        ],
        "Market Size": [2.5, 3.2, 1.8, 1.2, 2.1],
        "Growth Rate": [0.22, 0.35, 0.18, 0.28, 0.20],
        "Competition": [0.85, 0.75, 0.60, 0.55, 0.70],
        "Opportunity Score": [0.78, 0.82, 0.71, 0.68, 0.76]
    })

    fig_scatter = px.scatter(
        opportunities,
        x="Competition",
        y="Market Size",
        size="Opportunity Score",
        color="Growth Rate",
        hover_name="Niche",
        title="Market Opportunities Matrix",
        labels={
            "Competition": "Competition Level (0-1)",
            "Market Size": "Market Size ($B)",
            "Growth Rate": "Growth Rate (YoY)"
        },
        color_continuous_scale="Viridis"
    )
    fig_scatter.update_layout(height=500)
    st.plotly_chart(fig_scatter, use_container_width=True)

    # Opportunity rankings
    st.markdown("---")
    st.subheader("Top Opportunities by Score")

    fig_ranking = px.bar(
        opportunities.sort_values("Opportunity Score", ascending=False),
        x="Niche",
        y="Opportunity Score",
        title="Opportunity Ranking",
        color="Opportunity Score",
        color_continuous_scale="Greens"
    )
    st.plotly_chart(fig_ranking, use_container_width=True)


def show_pricing_strategy(predictions: dict):
    """Display pricing strategy recommendations"""
    st.subheader("💰 Pricing Strategy Recommendations")

    builds = predictions.get("builds", [])[:5]

    st.markdown("### Recommended Pricing by App Type")

    pricing_strategies = pd.DataFrame({
        "App Type": [
            "Premium Productivity",
            "Freemium Games",
            "Health & Fitness",
            "Finance Tools",
            "Education"
        ],
        "Recommended Price": ["$9.99-$19.99", "Free + IAP", "$4.99-$9.99", "$2.99-$7.99", "$4.99-$14.99"],
        "IAP Strategy": ["Advanced features", "Cosmetics + Power-ups", "Premium content", "Advanced analytics", "Courses"],
        "Annual Revenue/User": ["$150-300", "$20-50", "$30-60", "$25-75", "$40-100"]
    })

    st.dataframe(pricing_strategies, use_container_width=True)

    # Price sensitivity analysis
    st.markdown("---")
    st.subheader("Price Sensitivity by Category")

    price_data = pd.DataFrame({
        "Price Point": ["Free", "$0.99", "$2.99", "$4.99", "$9.99"],
        "Games": [0.05, 0.15, 0.25, 0.35, 0.20],
        "Productivity": [0.02, 0.08, 0.20, 0.40, 0.30],
        "Health": [0.03, 0.10, 0.25, 0.35, 0.27]
    })

    fig_price = px.bar(
        price_data,
        x="Price Point",
        y=["Games", "Productivity", "Health"],
        title="Expected User Adoption by Price Point",
        barmode="group",
        labels={"value": "% of Potential Users", "variable": "Category"}
    )
    fig_price.update_layout(height=400)
    st.plotly_chart(fig_price, use_container_width=True)


def show_marketing_plans(predictions: dict):
    """Display marketing strategy recommendations"""
    st.subheader("📢 Marketing Strategy Recommendations")

    st.markdown("""
    ### Launch Strategy by App Type

    **Freemium Apps** (Games, Productivity):
    1. Week 1-2: ASO optimization + soft launch
    2. Week 3-4: Influencer partnerships
    3. Week 5-8: Paid user acquisition campaigns
    4. Month 3+: Community building + retention

    **Premium Apps** (Health, Finance):
    1. Pre-launch: PR and partnership outreach
    2. Launch: Comprehensive press release
    3. Week 1-4: Content marketing + YouTube
    4. Month 2+: Paid search + partnerships

    **Subscription Apps** (Education, Entertainment):
    1. Launch with free trial (7-14 days)
    2. Email marketing for trial conversions
    3. Churn reduction campaigns
    4. Retention-focused features
    """)

    # Marketing channel allocation
    st.markdown("---")
    st.subheader("Recommended Marketing Budget Allocation")

    channels = pd.DataFrame({
        "Channel": [
            "App Store Optimization",
            "Paid Ads (Facebook/Google)",
            "Influencer Marketing",
            "Content Marketing",
            "PR & Partnerships",
            "Community Building",
            "Retention Marketing"
        ],
        "Freemium": [0.20, 0.35, 0.15, 0.10, 0.10, 0.05, 0.05],
        "Premium": [0.15, 0.15, 0.20, 0.25, 0.15, 0.05, 0.05],
        "Subscription": [0.10, 0.20, 0.10, 0.15, 0.15, 0.15, 0.15]
    })

    fig_allocation = px.bar(
        channels,
        x="Channel",
        y=["Freemium", "Premium", "Subscription"],
        title="Marketing Budget Allocation by App Type",
        barmode="group",
        labels={"value": "% of Budget", "variable": "App Model"}
    )
    fig_allocation.update_layout(height=400)
    st.plotly_chart(fig_allocation, use_container_width=True)

    # Timeline
    st.markdown("---")
    st.subheader("Go-to-Market Timeline")

    timeline = pd.DataFrame({
        "Phase": ["Pre-Launch", "Launch", "Growth", "Maturity"],
        "Duration": ["4 weeks", "1 week", "8 weeks", "Ongoing"],
        "Key Activities": [
            "ASO prep, PR outreach, Beta testing",
            "Launch PR, Day 1 push, Monitoring",
            "Paid ads, Content, Influencers",
            "Retention, New features, Scale"
        ],
        "Expected Growth": ["0%", "+0-50%", "+50-200%", "+10-30%"]
    })

    st.dataframe(timeline, use_container_width=True)


main()
