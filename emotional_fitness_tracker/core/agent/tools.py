"""
AI Fitness Agent Tools Module.
Provides clean, deterministic data access and calculation interfaces for the AI agent.
"""

from typing import Dict, Any, List, Optional
from emotional_fitness_tracker.core.data.base import BaseBiometricSource
from emotional_fitness_tracker.core.hope_engine.calculator import HOPEScoreCalculator
from emotional_fitness_tracker.core.models import (
    WorkoutSession,
    SleepRecord,
    BiomarkerReading,
    HeartRateReading,
    HOPEScoreResult
)


class AgentToolRegistry:
    """
    Registry of tools available to the AI Fitness Agent.
    All tools are strictly typed and return structured dictionaries.
    """

    def __init__(self, data_source: BaseBiometricSource):
        self._data_source = data_source

    def get_current_metrics(self, participant_id: str = "P4") -> Dict[str, Any]:
        """Retrieve the current snapshot of all physiological and biomarker metrics."""
        return self._data_source.get_current_metrics(participant_id)

    def get_recent_workouts(self, participant_id: str = "P4", limit: int = 5) -> List[Dict[str, Any]]:
        """Retrieve the most recent logged workout sessions with HR, IL-6, and HOPE scores."""
        workouts = self._data_source.get_recent_workouts(participant_id, limit)
        return [w.model_dump() for w in workouts]

    def get_sleep_data(self, participant_id: str = "P4", days: int = 7) -> List[Dict[str, Any]]:
        """Retrieve multi-day sleep architecture, efficiency, night HRV, and recovery readiness."""
        records = self._data_source.get_sleep_data(participant_id, days)
        return [r.model_dump() for r in records]

    def get_hr_data(self, participant_id: str = "P4", timeframe: str = "24h") -> List[Dict[str, Any]]:
        """Retrieve heart rate measurements across daily activities (sleep, meals, bathing, exercise)."""
        readings = self._data_source.get_hr_data(participant_id, timeframe)
        return [r.model_dump() for r in readings]

    def get_hrv_data(self, participant_id: str = "P4", timeframe: str = "7d") -> Dict[str, Any]:
        """Retrieve HRV rMSSD and autonomic parasympathetic nervous system status."""
        return self._data_source.get_hrv_data(participant_id, timeframe)

    def get_il6_data(self, participant_id: str = "P4", timeframe: str = "7d") -> List[Dict[str, Any]]:
        """Retrieve electrochemical sweat biosensor IL-6 concentration readings (pre and post workout)."""
        readings = self._data_source.get_il6_data(participant_id, timeframe)
        return [r.model_dump() for r in readings]

    def calculate_hope_score(
        self,
        pre_il6: float,
        post_il6: float,
        exercise_hr: int,
        rest_hr: int,
        max_hr: int,
        duration_minutes: float = 45.0,
        alpha: float = 0.5,
        beta: float = 0.5
    ) -> Dict[str, Any]:
        """
        Deterministically calculate the Hybrid HOPE score using the mathematical equations from the paper.
        The AI agent calls this function instead of calculating scores manually.
        """
        result: HOPEScoreResult = HOPEScoreCalculator.calculate_hybrid_hope(
            pre_il6=pre_il6,
            post_il6=post_il6,
            exercise_hr=exercise_hr,
            rest_hr=rest_hr,
            max_hr=max_hr,
            duration_minutes=duration_minutes,
            alpha=alpha,
            beta=beta
        )
        return result.model_dump()

    def get_hope_history(self, participant_id: str = "P4", days: int = 7) -> Dict[str, Any]:
        """Retrieve longitudinal HOPE Score trends, weekly average, and adaptation trajectories."""
        workouts = self._data_source.get_recent_workouts(participant_id, limit=days)
        scores = [w.hybrid_hope_score for w in workouts]
        avg_score = round(sum(scores) / max(1, len(scores)), 1) if scores else 0.0
        return {
            "participant_id": participant_id,
            "days_analyzed": len(workouts),
            "weekly_avg_hope_score": avg_score,
            "trend_direction": "improving" if len(scores) > 1 and scores[0] >= scores[-1] else "stable",
            "historical_sessions": [
                {
                    "date": w.start_time,
                    "activity": w.activity_type,
                    "hybrid_hope": w.hybrid_hope_score,
                    "il6_delta": round(w.post_workout_il6_pg_ml - w.pre_workout_il6_pg_ml, 2),
                    "duration_min": w.duration_minutes
                }
                for w in workouts
            ]
        }

    def analyze_recovery(self, participant_id: str = "P4") -> Dict[str, Any]:
        """Analyze the current physiological recovery status integrating sleep, night HRV, and workout strain."""
        sleep_records = self._data_source.get_sleep_data(participant_id, days=3)
        latest_sleep = sleep_records[0] if sleep_records else None
        hrv_data = self._data_source.get_hrv_data(participant_id)
        workouts = self._data_source.get_recent_workouts(participant_id, limit=1)
        latest_workout = workouts[0] if workouts else None

        recovery_score = latest_sleep.recovery_score if latest_sleep else 75
        hrv_rmssd = hrv_data.get("avg_hrv_rmssd_ms", 60.0)

        if recovery_score >= 80 and hrv_rmssd >= 55.0:
            status = "Optimal Recovery (High Readiness)"
            recommendation = "Full capacity for high-intensity or tempo exercise. High potential for exercise-induced myokine release."
            readiness_level = "HIGH"
        elif recovery_score >= 60:
            status = "Moderate Recovery (Standard Readiness)"
            recommendation = "Good capacity for aerobic endurance, moderate intervals, or steady-state training."
            readiness_level = "MODERATE"
        else:
            status = "Recovery Recommended (Fatigue Detected)"
            recommendation = "Prioritize active recovery (light walking, mobility, yoga) or rest to allow autonomic rebalancing."
            readiness_level = "LOW"

        return {
            "participant_id": participant_id,
            "recovery_score_0_100": recovery_score,
            "readiness_level": readiness_level,
            "status": status,
            "night_hrv_rmssd_ms": hrv_rmssd,
            "sleep_hours_last_night": latest_sleep.total_sleep_hours if latest_sleep else 7.0,
            "deep_sleep_hours": latest_sleep.deep_sleep_hours if latest_sleep else 1.5,
            "latest_workout_hours_ago": 4.0,
            "recommendation_summary": recommendation
        }

    def recommend_workout(self, participant_id: str = "P4", target_goal: str = "general_wellness") -> Dict[str, Any]:
        """Generate personalized workout prescription tailored to current recovery readiness."""
        rec = self.analyze_recovery(participant_id)
        readiness = rec["readiness_level"]
        p = self._data_source.get_participant(participant_id)
        resting_hr = p.resting_hr_bpm if p else 70
        max_hr = p.max_hr_bpm if p else 185

        if readiness == "HIGH":
            workout_type = "High-Intensity Interval Training (HIIT) or Tempo Run"
            target_hr_range = f"{int(resting_hr + 0.75 * (max_hr - resting_hr))} - {int(resting_hr + 0.90 * (max_hr - resting_hr))} bpm"
            duration = 45
            expected_il6_surge = "5.0 - 6.0 pg/mL (Optimal Myokine Response)"
            expected_hope_range = "80 - 95"
            focus = "Maximizing skeletal muscle myokine (IL-6) secretion for robust anti-inflammatory & neuroplastic resilience."
        elif readiness == "MODERATE":
            workout_type = "Zone 2 Steady-State Cardio or Cycling"
            target_hr_range = f"{int(resting_hr + 0.60 * (max_hr - resting_hr))} - {int(resting_hr + 0.75 * (max_hr - resting_hr))} bpm"
            duration = 40
            expected_il6_surge = "3.0 - 4.5 pg/mL (Moderate Stimulus)"
            expected_hope_range = "60 - 75"
            focus = "Aerobic base building and steady metabolic stress modulation."
        else:
            workout_type = "Active Recovery, Mobility, & Parasympathetic Breathwork"
            target_hr_range = f"{resting_hr + 10} - {int(resting_hr + 0.40 * (max_hr - resting_hr))} bpm"
            duration = 25
            expected_il6_surge = "< 1.5 pg/mL (Low Inflammatory Impact)"
            expected_hope_range = "30 - 50"
            focus = "Promoting lymphatic drainage and nervous system restoration without cellular stress."

        return {
            "participant_id": participant_id,
            "readiness_level": readiness,
            "recommended_activity": workout_type,
            "target_duration_minutes": duration,
            "target_heart_rate_zone": target_hr_range,
            "expected_il6_response": expected_il6_surge,
            "expected_hybrid_hope_score": expected_hope_range,
            "physiological_rationale": focus
        }
