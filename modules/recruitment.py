"""Recruitment analytics, athlete comparison, and routing helpers."""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd


def build_comparison_dataframe(athletes: List[Dict[str, Any]]) -> pd.DataFrame:
    """Create a normalized side-by-side comparison table for selected athletes."""
    rows = []
    for a in athletes:
        rows.append({
            "Athlete": a.get("full_name", "Unknown"),
            "Sport": a.get("selected_sport", "Unassigned"),
            "Age": a.get("age") or "-",
            "Location": a.get("location") or "-",
            "Eligibility": a.get("eligibility_status", "Eligible"),
            "Overall Score": round(float(a.get("latest_score") or 0.0), 1),
            "Fitness": round(float(a.get("latest_fitness") or 0.0), 1),
            "Speed (m/s)": round(float(a.get("latest_speed") or 0.0), 2),
            "Jump (cm)": round(float(a.get("latest_jump") or 0.0), 1),
            "Agility": round(float(a.get("latest_agility") or 0.0), 1),
            "Reaction (ms)": round(float(a.get("latest_reaction") or 0.0), 0),
            "Posture": round(float(a.get("latest_posture") or 0.0), 1),
            "Source": a.get("latest_source", "No Assessment"),
        })
    return pd.DataFrame(rows)


def compute_sport_stats(athletes: List[Dict[str, Any]]) -> pd.DataFrame:
    """Aggregate athlete count, average score, and top score by sport."""
    if not athletes:
        return pd.DataFrame(columns=["Sport", "Athletes", "Avg Score", "Top Score"])
    df = pd.DataFrame(athletes)
    grouped = (
        df.groupby("selected_sport", as_index=False)
        .agg(
            Athletes=("user_id", "count"),
            Avg_Score=("latest_score", lambda s: round(float(s.mean()), 1)),
            Top_Score=("latest_score", lambda s: round(float(s.max()), 1)),
        )
        .rename(columns={"selected_sport": "Sport", "Avg_Score": "Avg Score", "Top_Score": "Top Score"})
        .sort_values("Avg Score", ascending=False)
    )
    return grouped


def filter_top_talent(athletes: List[Dict[str, Any]], threshold: float = 80.0) -> List[Dict[str, Any]]:
    return [a for a in athletes if float(a.get("latest_score") or 0.0) >= threshold]
