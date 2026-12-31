"""Performance scoring, sport benchmark comparison, and AI recommendation engine."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from database.models import SPORT_BENCHMARKS


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return float(max(low, min(high, value)))


def compute_performance_bundle(
    sport: str,
    sprint_time_s: float,
    speed_mps: float,
    jump_height_cm: float,
    agility_score: float,
    reaction_time_ms: float,
    posture_score: float,
    fitness_score: float,
    is_demo: bool = False,
) -> Dict[str, Any]:
    """Convert raw athletic assessment metrics into normalized indices and recommendations."""
    bench = SPORT_BENCHMARKS.get(sport, SPORT_BENCHMARKS["Athletics"])

    # Normalize metrics to 0-100 scores
    sprint_idx = _clamp(100.0 - max(0.0, sprint_time_s - 3.60) * 42.0)
    speed_idx = _clamp((speed_mps / 9.5) * 100.0)
    combined_speed = round(0.45 * sprint_idx + 0.55 * speed_idx, 1)

    power_idx = round(_clamp((jump_height_cm / 80.0) * 100.0), 1)
    agility_idx = round(_clamp(agility_score), 1)
    reaction_idx = round(_clamp(100.0 - max(0.0, reaction_time_ms - 155.0) * 0.58), 1)
    posture_idx = round(_clamp(posture_score), 1)
    endurance_idx = round(_clamp(fitness_score), 1)

    overall_score = round(
        0.22 * combined_speed
        + 0.16 * power_idx
        + 0.18 * agility_idx
        + 0.12 * reaction_idx
        + 0.14 * posture_idx
        + 0.18 * endurance_idx,
        1,
    )

    if endurance_idx >= 85 and overall_score >= 82:
        fitness_status = "Peak Ready"
    elif endurance_idx >= 75:
        fitness_status = "Match Fit"
    elif endurance_idx >= 62:
        fitness_status = "Developing"
    else:
        fitness_status = "Needs Conditioning"

    if overall_score >= 88:
        talent_tier = "Elite Prospect"
    elif overall_score >= 80:
        talent_tier = "National Track"
    elif overall_score >= 70:
        talent_tier = "State Contender"
    else:
        talent_tier = "Emerging Talent"

    # Benchmark-driven AI recommendations
    recommendations: List[Dict[str, str]] = []
    if sprint_time_s > bench["sprint_time_s"] + 0.08:
        recommendations.append({
            "area": "Acceleration & Sprint",
            "priority": "High",
            "tip": (
                f"30m sprint ({sprint_time_s:.2f}s) trails the {sport} benchmark ({bench['sprint_time_s']:.2f}s). "
                "Add 2x/week sled pushes, wall drives, and 15m flying sprints."
            ),
        })
    if jump_height_cm < bench["jump_height_cm"] - 3.0:
        recommendations.append({
            "area": "Explosive Power",
            "priority": "High",
            "tip": (
                f"Vertical jump ({jump_height_cm:.1f} cm) is below the {sport} target ({bench['jump_height_cm']:.0f} cm). "
                "Program countermovement box jumps and trap-bar deadlifts (3x5)."
            ),
        })
    if agility_score < bench["agility_score"] - 2.0:
        recommendations.append({
            "area": "Change of Direction",
            "priority": "Medium",
            "tip": (
                f"Agility index ({agility_score:.1f}) has room for improvement vs target ({bench['agility_score']:.0f}). "
                "Run 5-10-5 pro-agility shuttles and deceleration stick drills."
            ),
        })
    if reaction_time_ms > bench["reaction_time_ms"] + 10.0:
        recommendations.append({
            "area": "Neural Reaction",
            "priority": "Medium",
            "tip": (
                f"Reaction latency ({reaction_time_ms:.0f} ms) is slower than {sport} average ({bench['reaction_time_ms']:.0f} ms). "
                "Incorporate visual light-pod drills and reactive split-step cues."
            ),
        })
    if posture_score < bench["posture_score"] - 2.0:
        recommendations.append({
            "area": "Biomechanics & Posture",
            "priority": "High",
            "tip": (
                f"Posture alignment ({posture_score:.1f}/100) indicates torso/knee drift risk. "
                "Prioritize core anti-rotation holds, hip flexor mobility, and single-leg stability."
            ),
        })
    if fitness_score < bench["fitness_score"] - 3.0:
        recommendations.append({
            "area": "Aerobic Conditioning",
            "priority": "Medium",
            "tip": (
                f"Fitness score ({fitness_score:.1f}) lags target ({bench['fitness_score']:.0f}). "
                "Add high-intensity interval shuttles (15s on / 15s off, 2x8 min)."
            ),
        })

    if not recommendations:
        recommendations.append({
            "area": "Peak Optimization",
            "priority": "Low",
            "tip": (
                f"All primary metrics meet or exceed {sport} benchmark targets! "
                "Shift focus to taper strategy, match IQ, and micro-recovery tracking."
            ),
        })

    source_prefix = "Simulated demo evaluation" if is_demo else "AI-measured assessment"
    ai_summary = (
        f"{source_prefix} for {sport}: Overall index {overall_score}/100 ({talent_tier}) "
        f"with {fitness_status} conditioning. Strongest pillar is "
        f"{max({'Speed': combined_speed, 'Power': power_idx, 'Agility': agility_idx, 'Reaction': reaction_idx, 'Posture': posture_idx, 'Endurance': endurance_idx}.items(), key=lambda kv: kv[1])[0]}."
    )

    return {
        "overall_score": overall_score,
        "speed_index": combined_speed,
        "power_index": power_idx,
        "agility_index": agility_idx,
        "reaction_index": reaction_idx,
        "posture_index": posture_idx,
        "endurance_index": endurance_idx,
        "fitness_status": fitness_status,
        "talent_tier": talent_tier,
        "ai_summary": ai_summary,
        "recommendations": recommendations,
    }


def generate_demo_metrics(sport: str, level: str = "State Level", seed: int | None = None) -> Dict[str, float]:
    """Generate realistic sport-calibrated sample metrics for Demo Assessment Mode."""
    rng = np.random.default_rng(seed)
    bench = SPORT_BENCHMARKS.get(sport, SPORT_BENCHMARKS["Athletics"])
    level_shift = {
        "Beginner": -12.0,
        "Intermediate": -6.0,
        "District Level": -2.0,
        "State Level": 1.5,
        "National Level": 5.5,
        "Elite": 9.0,
    }.get(level, 0.0)

    return {
        "sprint_time_s": round(max(3.55, bench["sprint_time_s"] - level_shift * 0.02 + rng.normal(0, 0.12)), 2),
        "speed_mps": round(max(5.5, bench["speed_mps"] + level_shift * 0.06 + rng.normal(0, 0.25)), 2),
        "jump_height_cm": round(max(32.0, bench["jump_height_cm"] + level_shift * 0.8 + rng.normal(0, 3.0)), 1),
        "agility_score": round(_clamp(bench["agility_score"] + level_shift * 0.7 + rng.normal(0, 3.2), 45, 98), 1),
        "reaction_time_ms": round(max(150.0, bench["reaction_time_ms"] - level_shift * 2.0 + rng.normal(0, 10.0)), 0),
        "posture_score": round(_clamp(bench["posture_score"] + level_shift * 0.55 + rng.normal(0, 3.0), 48, 98), 1),
        "fitness_score": round(_clamp(bench["fitness_score"] + level_shift * 0.65 + rng.normal(0, 3.0), 50, 99), 1),
    }


def calculate_trend_delta(assessments: List[Dict[str, Any]]) -> float:
    """Return latest minus previous overall score (assumes newest-first list)."""
    if len(assessments) < 2:
        return 0.0
    return round(float(assessments[0]["overall_score"]) - float(assessments[1]["overall_score"]), 1)
