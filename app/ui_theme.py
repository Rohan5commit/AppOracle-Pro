"""
Shared UI theme, Plotly styling, lineage banners, and empty states.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Dict, Optional

import plotly.graph_objects as go
import streamlit as st

from data.health import get_ingest_health
from metrics.estimates import MODEL_VERSION

BRAND_PRIMARY = "#2563eb"
BRAND_SECONDARY = "#7c3aed"
BRAND_ACCENT = "#06b6d4"
PLOTLY_TEMPLATE = "plotly_white"
SEQUENTIAL_SCALE = "Blues"
CATEGORICAL_SCALE = "Plotly"


def apply_chart_style(fig: go.Figure, height: int = 420) -> go.Figure:
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        height=height,
        margin=dict(l=40, r=24, t=48, b=40),
        font=dict(family="Inter, system-ui, sans-serif", size=13),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=[BRAND_PRIMARY, BRAND_SECONDARY, BRAND_ACCENT, "#10b981", "#f59e0b"],
    )
    return fig


def plotly_config() -> Dict[str, Any]:
    return {"displayModeBar": False, "responsive": True}


def render_lineage_banner(extra: Optional[str] = None) -> None:
    """Show data lineage: app count, last ingest, model version, AI mode."""
    try:
        health = get_ingest_health()
        try:
            from ai_simulations import resolve_ai_provider
            ai_mode = resolve_ai_provider()
        except Exception:
            ai_mode = os.getenv("AI_PROVIDER", "auto")
        parts = [
            f"**{health['total_apps']}** apps",
            f"**{health['apps_with_reviews_pct']}%** with reviews",
            f"model **{MODEL_VERSION}**",
            f"AI **{ai_mode}**",
        ]
        if health.get("last_ingest"):
            parts.append(f"last ingest `{health['last_ingest'][:19]}`")
        if extra:
            parts.append(extra)
        st.caption(" · ".join(parts))
    except Exception:
        st.caption(f"model **{MODEL_VERSION}** · lineage unavailable")


def render_empty_state(
    title: str = "No data yet",
    message: str = "Load demo data or run the pipeline from Settings.",
    show_actions: bool = True,
) -> None:
    st.markdown(
        f"""
        <motion.div style="
            padding: 2rem;
            border-radius: 12px;
            border: 1px dashed #cbd5e1;
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            text-align: center;
        ">
            <h3 style="margin:0;color:#0f172a;">{title}</h3>
            <p style="color:#64748b;">{message}</p>
        </motion.div>
        """,
        unsafe_allow_html=True,
    )
    if show_actions:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Load demo data", key=f"empty_seed_{title}"):
                from data.seed import seed_demo_data
                seed_demo_data(force=True)
                st.cache_data.clear()
                st.rerun()
        with c2:
            st.info("Settings → Pipeline → Run Full Pipeline")


def page_header(title: str, subtitle: str) -> None:
    st.title(title)
    st.markdown(f"#### {subtitle}")
    render_lineage_banner()
