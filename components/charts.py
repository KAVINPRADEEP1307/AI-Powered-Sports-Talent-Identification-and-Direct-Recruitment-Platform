"""Interactive Plotly visualizations tailored for NEXATHLETE AI dark sports theme."""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

_BASE_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(11, 22, 44, 0.58)",
    font=dict(color="#E2E8F0", family="sans-serif"),
    margin=dict(l=24, r=24, t=46, b=24),
    xaxis=dict(gridcolor="rgba(148,163,184,0.12)", zerolinecolor="rgba(148,163,184,0.18)"),
    yaxis=dict(gridcolor="rgba(148,163,184,0.12)", zerolinecolor="rgba(148,163,184,0.18)"),
)


def performance_trend_chart(assessments: List[Dict[str, Any]], title: str = "Performance Trajectory") -> go.Figure:
    ordered = list(reversed(assessments))
    df = pd.DataFrame([
        {
            "Date": str(a["created_at"])[:10] + f" (#{a['id']})",
            "Overall Score": float(a["overall_score"]),
            "Fitness": float(a["fitness_score"]),
            "Posture": float(a["posture_score"]),
            "Source": "Demo Simulation" if a.get("is_demo") else "AI Measured",
        }
        for a in ordered
    ])
    fig = go.Figure()
    if not df.empty:
        fig.add_trace(go.Scatter(
            x=df["Date"], y=df["Overall Score"], mode="lines+markers",
            name="Overall Score", line=dict(color="#00D4FF", width=3),
            marker=dict(size=9, color="#00FF87", line=dict(width=2, color="#04101D")),
            hovertemplate="<b>%{x}</b><br>Overall: %{y:.1f}<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=df["Date"], y=df["Fitness"], mode="lines+markers",
            name="Fitness", line=dict(color="#00FF87", width=2, dash="dash"),
            marker=dict(size=6),
        ))
        fig.add_trace(go.Scatter(
            x=df["Date"], y=df["Posture"], mode="lines+markers",
            name="Posture", line=dict(color="#818CF8", width=2, dash="dot"),
            marker=dict(size=6),
        ))
    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        yaxis_range=[40, 100],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=340,
    )
    return fig


def score_gauge_chart(score: float, label: str = "Overall Talent Index", accent: str = "#00D4FF") -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=float(score),
        number=dict(font=dict(color="#FFFFFF", size=40), suffix=""),
        title=dict(text=label, font=dict(color="#94A3B8", size=14)),
        gauge=dict(
            axis=dict(range=[0, 100], tickcolor="#64748B"),
            bar=dict(color=accent),
            bgcolor="rgba(15, 29, 56, 0.8)",
            borderwidth=0,
            steps=[
                dict(range=[0, 60], color="rgba(239, 68, 68, 0.22)"),
                dict(range=[60, 78], color="rgba(255, 184, 0, 0.22)"),
                dict(range=[78, 100], color="rgba(0, 255, 135, 0.20)"),
            ],
            threshold=dict(line=dict(color="#00FF87", width=3), thickness=0.75, value=85),
        ),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        height=265,
        margin=dict(l=20, r=20, t=38, b=16),
    )
    return fig


def athlete_radar_chart(series_map: Dict[str, Dict[str, float]], title: str = "Athletic Pillar Radar") -> go.Figure:
    categories = ["Speed", "Power", "Agility", "Reaction", "Posture", "Endurance"]
    palette = ["#00D4FF", "#00FF87", "#818CF8", "#FFB800", "#F472B6"]
    fig = go.Figure()
    for idx, (name, metrics) in enumerate(series_map.items()):
        values = [float(metrics.get(c, 0.0)) for c in categories]
        values.append(values[0])
        color = palette[idx % len(palette)]
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=categories + [categories[0]],
            fill="toself",
            name=name,
            line=dict(color=color, width=2.5),
            fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.16)",
        ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        polar=dict(
            bgcolor="rgba(11, 22, 44, 0.58)",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(148,163,184,0.2)"),
            angularaxis=dict(gridcolor="rgba(148,163,184,0.2)"),
        ),
        legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
        height=360,
        margin=dict(l=32, r=32, t=46, b=42),
    )
    return fig


def sport_distribution_chart(sport_df: pd.DataFrame, title: str = "Sport-Wise Talent Pool") -> go.Figure:
    if sport_df.empty:
        return go.Figure()
    fig = px.bar(
        sport_df,
        x="Sport",
        y="Athletes",
        color="Avg Score",
        text="Athletes",
        color_continuous_scale=["#0EA5E9", "#00D4FF", "#00FF87"],
    )
    fig.update_traces(textposition="outside", marker_line_width=0)
    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        height=320,
    )
    return fig


def top_talent_bar_chart(athletes: List[Dict[str, Any]], title: str = "Top Performing Athletes") -> go.Figure:
    if not athletes:
        return go.Figure()
    df = pd.DataFrame(athletes[:10]).sort_values("latest_score", ascending=True)
    fig = go.Figure(go.Bar(
        x=df["latest_score"],
        y=df["full_name"] + " (" + df["selected_sport"] + ")",
        orientation="h",
        marker=dict(
            color=df["latest_score"],
            colorscale=[[0, "#00D4FF"], [1, "#00FF87"]],
        ),
        text=[f"{v:.1f}" for v in df["latest_score"]],
        textposition="outside",
    ))
    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC")),
        xaxis_range=[0, 108],
        height=340,
    )
    return fig


def joint_angles_chart(angles: Dict[str, float]) -> go.Figure:
    if not angles:
        return go.Figure()
    items = [(k.replace("_", " ").title(), float(v)) for k, v in angles.items()]
    df = pd.DataFrame(items, columns=["Joint", "Angle (°)"])
    fig = px.bar(
        df,
        x="Joint",
        y="Angle (°)",
        color="Angle (°)",
        text="Angle (°)",
        color_continuous_scale=["#818CF8", "#00D4FF", "#00FF87"],
    )
    fig.update_traces(texttemplate="%{text:.1f}°", textposition="outside")
    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(text="Tracked Body Joint Angles (Degrees)", font=dict(size=15, color="#F8FAFC")),
        height=300,
    )
    return fig


def recruitment_funnel_chart(total: int, eligible: int, shortlisted: int, invited: int, accepted: int) -> go.Figure:
    fig = go.Figure(go.Funnel(
        y=["Total Pool", "Eligible", "Shortlisted", "Invited", "Accepted"],
        x=[total, eligible, shortlisted, invited, accepted],
        textinfo="value+percent initial",
        marker=dict(color=["#1E3A8A", "#0284C7", "#00D4FF", "#818CF8", "#00FF87"]),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        title=dict(text="Recruitment Routing Pipeline", font=dict(size=15, color="#F8FAFC")),
        height=320,
        margin=dict(l=20, r=20, t=46, b=16),
    )
    return fig
