"""
HOPE Score Calculation Engine.

Implements the deterministic Hybrid HOPE Score methodology defined in:
'Performance Analysis of Exercise-Induced Myokine Response Using IL-6 Sensors and Heartbeat Detectors for Stress Monitoring'
by Harshita Choudhury, Amish Mathur, Suchitra Shankar Srivastava, Mughilesh Bala B.A., Pulkit Singh, Veer Chandra.

Equations:
  (1) HOPE Score (IL-6) = ((IL6_post - IL6_pre) / Baseline Threshold) * 100
  (2) HOPE Score HR Raw = (Exercise HR - Resting HR) * Duration Factor
  (3) Normalized HOPE Score HR = [((HR_exercise - HR_rest) * Duration Factor) * 100] / (HR_max - HR_rest)
  (4) Final Hybrid HOPE Score = alpha * HOPE Score_IL6 + beta * Normalized HOPE Score_HR
"""

from typing import Tuple, Dict, Any, Optional
from emotional_fitness_tracker.core.models import (
    HOPEScoreResult,
    ResilienceCategory,
    HOPECalculationRequest
)


class HOPEScoreCalculator:
    """
    Deterministic, modular calculation engine for the Hybrid HOPE Score.
    The AI agent relies on this engine for all quantitative calculations.
    """

    DEFAULT_BASELINE_THRESHOLD = 5.3  # Standard reference delta (0.2 -> 5.5 pg/mL = 5.3)
    DEFAULT_ALPHA = 0.5
    DEFAULT_BETA = 0.5
    DEFAULT_TARGET_DURATION_MIN = 45.0

    @classmethod
    def calculate_il6_component(
        cls,
        il6_pre: float,
        il6_post: float,
        baseline_threshold: float = DEFAULT_BASELINE_THRESHOLD,
        clamp_bounds: bool = True
    ) -> Tuple[float, float]:
        """
        Equation (1):
        HOPE Score (IL-6) = ((IL6_post - IL6_pre) / Baseline Threshold) * 100

        Returns:
            (hope_il6_score, il6_delta)
        """
        if baseline_threshold <= 0:
            baseline_threshold = cls.DEFAULT_BASELINE_THRESHOLD

        il6_delta = max(0.0, il6_post - il6_pre)
        raw_score = (il6_delta / baseline_threshold) * 100.0

        if clamp_bounds:
            score = max(0.0, min(100.0, raw_score))
        else:
            score = raw_score

        return round(score, 2), round(il6_delta, 3)

    @classmethod
    def calculate_hr_component(
        cls,
        exercise_hr: int,
        rest_hr: int,
        max_hr: int,
        duration_minutes: float,
        target_duration_minutes: float = DEFAULT_TARGET_DURATION_MIN,
        clamp_bounds: bool = True
    ) -> Tuple[float, float, float]:
        """
        Equations (2) & (3):
        Duration Factor = min(1.0, duration_minutes / target_duration_minutes)
        Raw HR HOPE = (Exercise HR - Resting HR) * Duration Factor
        Normalized HR HOPE = [((HR_exercise - HR_rest) * Duration Factor) * 100] / (HR_max - HR_rest)

        Returns:
            (normalized_hr_hope, raw_hr_hope, duration_factor)
        """
        # Validation and safety guards
        if rest_hr >= max_hr:
            max_hr = rest_hr + 40

        if exercise_hr < rest_hr:
            exercise_hr = rest_hr

        if target_duration_minutes <= 0:
            target_duration_minutes = cls.DEFAULT_TARGET_DURATION_MIN

        # Duration factor reflects sustained effort scaling (standard 45-min reference target)
        duration_factor = min(1.0, max(0.1, duration_minutes / target_duration_minutes))

        hr_reserve_used = max(0, exercise_hr - rest_hr)
        total_hr_reserve = max(1, max_hr - rest_hr)

        raw_hr_hope = hr_reserve_used * duration_factor
        raw_normalized = (raw_hr_hope * 100.0) / total_hr_reserve

        if clamp_bounds:
            normalized_hr_hope = max(0.0, min(100.0, raw_normalized))
        else:
            normalized_hr_hope = raw_normalized

        return round(normalized_hr_hope, 2), round(raw_hr_hope, 2), round(duration_factor, 3)

    @classmethod
    def calculate_hybrid_hope(
        cls,
        pre_il6: float,
        post_il6: float,
        exercise_hr: int,
        rest_hr: int,
        max_hr: int,
        duration_minutes: float = 45.0,
        target_duration_minutes: float = DEFAULT_TARGET_DURATION_MIN,
        baseline_threshold: float = DEFAULT_BASELINE_THRESHOLD,
        alpha: float = DEFAULT_ALPHA,
        beta: float = DEFAULT_BETA,
        is_simulated: bool = True
    ) -> HOPEScoreResult:
        """
        Equation (4):
        Final Hybrid HOPE Score = alpha * HOPE Score_IL6 + beta * Normalized HOPE Score_HR
        """
        # Normalize alpha and beta to sum to 1.0 if both non-zero
        total_weight = alpha + beta
        if total_weight > 0:
            norm_alpha = alpha / total_weight
            norm_beta = beta / total_weight
        else:
            norm_alpha, norm_beta = 0.5, 0.5

        # Compute individual components
        il6_score, il6_delta = cls.calculate_il6_component(
            il6_pre=pre_il6,
            il6_post=post_il6,
            baseline_threshold=baseline_threshold
        )

        hr_normalized, hr_raw, duration_factor = cls.calculate_hr_component(
            exercise_hr=exercise_hr,
            rest_hr=rest_hr,
            max_hr=max_hr,
            duration_minutes=duration_minutes,
            target_duration_minutes=target_duration_minutes
        )

        # Combine according to Eq (4)
        raw_final = (norm_alpha * il6_score) + (norm_beta * hr_normalized)
        final_score = round(max(0.0, min(100.0, raw_final)), 2)

        # Categorize resilience
        category, interpretation = cls._categorize_resilience(
            final_score=final_score,
            il6_delta=il6_delta,
            hr_normalized=hr_normalized
        )

        breakdown = {
            "equation_1_il6": {
                "formula": "((IL6_post - IL6_pre) / Baseline Threshold) * 100",
                "inputs": {
                    "il6_pre": pre_il6,
                    "il6_post": post_il6,
                    "il6_delta": il6_delta,
                    "baseline_threshold": baseline_threshold
                },
                "result_score": il6_score
            },
            "equation_2_hr_raw": {
                "formula": "(Exercise HR - Resting HR) * Duration Factor",
                "inputs": {
                    "exercise_hr": exercise_hr,
                    "rest_hr": rest_hr,
                    "duration_factor": duration_factor,
                    "duration_minutes": duration_minutes
                },
                "result_raw": hr_raw
            },
            "equation_3_hr_normalized": {
                "formula": "[((HR_exercise - HR_rest) * Duration Factor) * 100] / (HR_max - HR_rest)",
                "inputs": {
                    "hr_exercise": exercise_hr,
                    "hr_rest": rest_hr,
                    "hr_max": max_hr,
                    "hr_reserve_fraction": round((exercise_hr - rest_hr) / max(1, max_hr - rest_hr), 3),
                    "duration_factor": duration_factor
                },
                "result_score": hr_normalized
            },
            "equation_4_hybrid": {
                "formula": "alpha * HOPE_IL6 + beta * Normalized_HOPE_HR",
                "weights": {
                    "alpha": round(norm_alpha, 3),
                    "beta": round(norm_beta, 3)
                },
                "components": {
                    "weighted_il6": round(norm_alpha * il6_score, 2),
                    "weighted_hr": round(norm_beta * hr_normalized, 2)
                },
                "final_score": final_score
            }
        }

        return HOPEScoreResult(
            hope_il6_component=il6_score,
            hope_hr_raw=hr_raw,
            hope_hr_normalized=hr_normalized,
            final_hybrid_hope_score=final_score,
            alpha_weight=round(norm_alpha, 3),
            beta_weight=round(norm_beta, 3),
            duration_factor=duration_factor,
            il6_delta_pg_ml=il6_delta,
            resilience_category=category,
            interpretation=interpretation,
            is_simulated_data=is_simulated,
            formula_breakdown=breakdown
        )

    @classmethod
    def calculate_from_request(cls, req: HOPECalculationRequest) -> HOPEScoreResult:
        """Helper to process an API request model directly."""
        return cls.calculate_hybrid_hope(
            pre_il6=req.pre_il6,
            post_il6=req.post_il6,
            exercise_hr=req.exercise_hr,
            rest_hr=req.rest_hr,
            max_hr=req.max_hr,
            duration_minutes=req.duration_minutes,
            target_duration_minutes=req.target_duration_minutes,
            baseline_threshold=req.baseline_threshold,
            alpha=req.alpha,
            beta=req.beta
        )

    @classmethod
    def _categorize_resilience(
        cls,
        final_score: float,
        il6_delta: float,
        hr_normalized: float
    ) -> Tuple[ResilienceCategory, str]:
        """
        Maps numerical HOPE score to research-grounded resilience category and narrative interpretation.
        """
        if final_score >= 80.0:
            category = ResilienceCategory.OPTIMAL_ADAPTATION
            interpretation = (
                f"Exceptional myokine surge (delta: {il6_delta:.2f} pg/mL) combined with high cardiovascular stimulus "
                f"(HR component: {hr_normalized:.1f}/100). Triggers peak anti-inflammatory signaling and robust neuro-emotional resilience."
            )
        elif final_score >= 60.0:
            category = ResilienceCategory.MODERATE_STIMULUS
            interpretation = (
                f"Effective adaptive training stimulus (delta: {il6_delta:.2f} pg/mL). "
                f"Promotes balanced metabolic signaling and steady psychological stress buffering."
            )
        elif final_score >= 40.0:
            category = ResilienceCategory.MILD_STIMULUS
            interpretation = (
                f"Mild physiological engagement (delta: {il6_delta:.2f} pg/mL). "
                f"Suitable for active recovery or aerobic maintenance."
            )
        elif final_score >= 20.0:
            category = ResilienceCategory.SUB_THRESHOLD
            interpretation = (
                f"Low-intensity activity below optimal myokine triggering threshold. "
                f"Provides baseline cardiovascular maintenance with minimal molecular resilience surge."
            )
        else:
            category = ResilienceCategory.RECOVERY_RECOMMENDED
            interpretation = (
                "Insufficient adaptive stimulus or elevated resting fatigue. "
                "Prioritize parasympathetic recovery, hydration, and sleep before intense training."
            )

        return category, interpretation
