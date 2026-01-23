"""
AppOracle Pro - Main Streamlit Application

A comprehensive data analytics platform for monitoring and analyzing application
metrics from Apple and Google ecosystems.
"""

import streamlit as st
import os
from dotenv import load_dotenv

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

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(label="Total Apps Tracked", value="2,847", delta="154 new")

    with col2:
        st.metric(label="Avg Rating", value="4.2", delta="+0.1")

    with col3:
        st.metric(label="Updated Today", value="432", delta="↑ 12%")

    with col4:
        st.metric(label="Est. Downloads", value="1.2B", delta="↑ 8%")

    st.markdown("---")

    st.subheader("Quick Stats")
    st.info("📈 Dashboard functionality coming soon. See project_knowledge.md for schema details.")

    # Placeholder for charts
    st.subheader("Top Apps by Category")
    st.warning("⏳ Data visualization module under development")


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
            ["Growth Rate", "Popularity Index", "Trend Score", "Category Distribution"]
        )

    with col2:
        granularity = st.selectbox(
            "Granularity",
            ["Daily", "Weekly", "Monthly"]
        )

    st.info("🔍 Advanced analytics features coming soon.")


def show_settings():
    """Settings and configuration page"""
    st.header("Settings & Configuration")

    st.subheader("Database Configuration")
    st.info("🔧 Current database configuration from .env file")

    db_url = os.getenv("DATABASE_URL", "sqlite:///./apporacle.db")
    st.text_input("Database URL:", value=db_url, disabled=True)

    st.subheader("Data Sources")
    st.markdown("""
    - **Apple RSS Feed**: Daily App Store updates
    - **Google Challenges**: Development challenges and announcements
    """)

    st.subheader("About")
    st.markdown("""
    **AppOracle Pro v1.0**

    A comprehensive data analytics platform for the app ecosystem.

    Built with:
    - Streamlit for UI
    - SQLAlchemy for data persistence
    - Pandas for data analysis
    - Plotly for visualizations

    See `README.md` and `project_knowledge.md` for full documentation.
    """)


if __name__ == "__main__":
    main()
