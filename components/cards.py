"""Global dark sports-tech CSS theme, metric cards, and reusable UI widgets."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Optional

import streamlit as st


def encode_image_base64(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    return base64.b64encode(path.read_bytes()).decode("utf-8")


def inject_global_css(accent: str = "#00D4FF") -> None:
    """Inject premium dark navy / black / electric blue / neon green CSS styling."""
    st.markdown(
        f"""
        <style>
            /* Hide default Streamlit multipage sidebar links */
            [data-testid="stSidebarNav"] {{ display: none !important; }}
            [data-testid="stHeader"] {{
                background: rgba(5, 9, 20, 0.72) !important;
                backdrop-filter: blur(12px);
            }}
            footer {{ visibility: hidden; }}

            .stApp {{
                background: radial-gradient(circle at 12% 18%, rgba(0, 212, 255, 0.08), transparent 36%),
                            radial-gradient(circle at 88% 82%, rgba(0, 255, 135, 0.07), transparent 34%),
                            linear-gradient(160deg, #050914 0%, #070E20 50%, #040812 100%);
                color: #F1F5F9;
            }}

            section[data-testid="stSidebar"] {{
                background: linear-gradient(180deg, #060C1B 0%, #091328 100%) !important;
                border-right: 1px solid rgba(0, 212, 255, 0.16);
            }}

            .block-container {{
                padding-top: 1.5rem;
                padding-bottom: 2.5rem;
                max-width: 1360px;
            }}

            /* Headings & typography */
            h1, h2, h3, h4 {{
                letter-spacing: -0.02em;
                color: #F8FAFC !important;
            }}

            .nex-gradient-title {{
                font-size: 2.05rem;
                font-weight: 800;
                background: linear-gradient(90deg, #FFFFFF 0%, {accent} 55%, #00FF87 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                margin-bottom: 0.2rem;
                line-height: 1.15;
            }}

            .nex-hero-banner {{
                background: linear-gradient(125deg, rgba(10, 22, 46, 0.92), rgba(5, 13, 30, 0.96));
                border: 1px solid rgba(0, 212, 255, 0.22);
                border-radius: 18px;
                padding: 20px 24px;
                margin-bottom: 18px;
                box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
            }}

            .nex-card {{
                background: linear-gradient(145deg, rgba(13, 24, 48, 0.88), rgba(8, 16, 33, 0.94));
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 16px;
                padding: 18px 20px;
                margin-bottom: 14px;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
            }}

            .nex-kpi {{
                background: linear-gradient(155deg, rgba(14, 27, 54, 0.92), rgba(7, 15, 31, 0.96));
                border: 1px solid rgba(0, 212, 255, 0.18);
                border-top: 3px solid {accent};
                border-radius: 15px;
                padding: 16px 18px;
                margin-bottom: 12px;
                transition: transform 0.18s ease, border-color 0.18s ease;
            }}
            .nex-kpi:hover {{
                transform: translateY(-2px);
                border-color: rgba(0, 255, 135, 0.45);
            }}
            .nex-kpi-label {{
                font-size: 0.78rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: #94A3B8;
                font-weight: 600;
            }}
            .nex-kpi-value {{
                font-size: 1.78rem;
                font-weight: 800;
                color: #F8FAFC;
                margin: 4px 0 2px 0;
                line-height: 1.15;
            }}
            .nex-kpi-sub {{
                font-size: 0.8rem;
                color: #00FF87;
                font-weight: 500;
            }}

            .nex-badge {{
                display: inline-block;
                padding: 3px 10px;
                border-radius: 999px;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.05em;
                text-transform: uppercase;
            }}
            .nex-badge-blue {{
                background: rgba(0, 212, 255, 0.16);
                color: #38BDF8;
                border: 1px solid rgba(0, 212, 255, 0.4);
            }}
            .nex-badge-green {{
                background: rgba(0, 255, 135, 0.14);
                color: #00FF87;
                border: 1px solid rgba(0, 255, 135, 0.4);
            }}
            .nex-badge-amber {{
                background: rgba(255, 184, 0, 0.14);
                color: #FBBF24;
                border: 1px solid rgba(255, 184, 0, 0.45);
            }}
            .nex-badge-red {{
                background: rgba(239, 68, 68, 0.15);
                color: #F87171;
                border: 1px solid rgba(239, 68, 68, 0.45);
            }}
            .nex-badge-purple {{
                background: rgba(129, 140, 248, 0.16);
                color: #A5B4FC;
                border: 1px solid rgba(129, 140, 248, 0.45);
            }}

            /* Buttons */
            .stButton > button {{
                border-radius: 10px;
                font-weight: 600;
                border: 1px solid rgba(0, 212, 255, 0.35);
                background: rgba(12, 24, 48, 0.9);
                color: #F1F5F9;
                transition: all 0.16s ease;
            }}
            .stButton > button:hover {{
                border-color: #00FF87;
                color: #00FF87;
                background: rgba(0, 255, 135, 0.08);
            }}
            .stButton > button[kind="primary"] {{
                background: linear-gradient(90deg, {accent} 0%, #00FF87 100%);
                color: #04101D !important;
                border: none;
                font-weight: 700;
            }}
            .stButton > button[kind="primary"]:hover {{
                filter: brightness(1.08);
                color: #04101D !important;
            }}

            /* Sidebar navigation radio styling */
            section[data-testid="stSidebar"] .stRadio > div {{
                gap: 5px;
            }}
            section[data-testid="stSidebar"] .stRadio label {{
                background: rgba(15, 29, 56, 0.45);
                border: 1px solid rgba(148, 163, 184, 0.12);
                border-radius: 10px;
                padding: 8px 12px;
                margin: 0 !important;
                transition: all 0.15s ease;
            }}
            section[data-testid="stSidebar"] .stRadio label:hover {{
                border-color: {accent};
                background: rgba(0, 212, 255, 0.1);
            }}

            /* Tabs */
            .stTabs [data-baseweb="tab-list"] {{
                gap: 8px;
                background: rgba(10, 20, 40, 0.55);
                padding: 6px;
                border-radius: 12px;
                border: 1px solid rgba(148, 163, 184, 0.14);
            }}
            .stTabs [data-baseweb="tab"] {{
                border-radius: 8px;
                color: #CBD5E1;
                font-weight: 600;
            }}
            .stTabs [aria-selected="true"] {{
                background: linear-gradient(90deg, rgba(0, 212, 255, 0.22), rgba(0, 255, 135, 0.18)) !important;
                color: #FFFFFF !important;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtitle: str = "", accent: str = "#00D4FF", sub_color: str = "#00FF87") -> None:
    st.markdown(
        f"""
        <div class="nex-kpi" style="border-top-color:{accent};">
            <div class="nex-kpi-label">{label}</div>
            <div class="nex-kpi-value">{value}</div>
            <div class="nex-kpi-sub" style="color:{sub_color};">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, badge_text: str = "", badge_class: str = "nex-badge-blue") -> None:
    badge_html = f'<span class="nex-badge {badge_class}" style="margin-bottom:6px;">{badge_text}</span>' if badge_text else ""
    st.markdown(
        f"""
        <div class="nex-hero-banner">
            {badge_html}
            <div class="nex-gradient-title">{title}</div>
            <div style="color:#94A3B8;font-size:0.95rem;">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_source_badge(source_label: str, is_demo: bool) -> str:
    if is_demo or "demo" in (source_label or "").lower():
        return f'<span class="nex-badge nex-badge-amber">DEMO • {source_label}</span>'
    return f'<span class="nex-badge nex-badge-green">AI • {source_label}</span>'


def render_status_badge(status: str) -> str:
    st_low = (status or "").lower()
    cls = {
        "approved": "nex-badge-green",
        "completed": "nex-badge-blue",
        "accepted": "nex-badge-green",
        "eligible": "nex-badge-green",
        "pending": "nex-badge-amber",
        "provisional": "nex-badge-amber",
        "under review": "nex-badge-purple",
        "rejected": "nex-badge-red",
        "declined": "nex-badge-red",
        "withdrawn": "nex-badge-red",
        "ineligible": "nex-badge-red",
    }.get(st_low, "nex-badge-blue")
    return f'<span class="nex-badge {cls}">{status.upper()}</span>'
