"""
Unit tests for the deterministic HOPE calculation engine.
"""

import unittest
from emotional_fitness_tracker.core.hope_engine.calculator import HOPEScoreCalculator
from emotional_fitness_tracker.core.models import ResilienceCategory, HOPECalculationRequest


class TestHOPEEngine(unittest.TestCase):

    def test_equation_1_il6_paper_benchmark(self):
        """Test Eq 1 with paper values: 0.2 -> 5.5 pg/mL with 5.3 baseline threshold."""
        score, delta = HOPEScoreCalculator.calculate_il6_component(
            il6_pre=0.2,
            il6_post=5.5,
            baseline_threshold=5.3
        )
        self.assertEqual(delta, 5.3)
        self.assertEqual(score, 100.0)

    def test_equation_1_partial_surge(self):
        """Test Eq 1 with smaller delta: 0.2 -> 2.85 pg/mL (delta 2.65 = 50%)."""
        score, delta = HOPEScoreCalculator.calculate_il6_component(
            il6_pre=0.2,
            il6_post=2.85,
            baseline_threshold=5.3
        )
        self.assertEqual(delta, 2.65)
        self.assertEqual(score, 50.0)

    def test_equation_2_and_3_person_4_heart_rate(self):
        """
        Test Eq 2 & 3 with Person 4:
        Resting HR = 85, Exercise HR = 180, Max HR = 195, Duration = 45 min.
        Total HR Reserve = 195 - 85 = 110.
        HR Reserve Used = 180 - 85 = 95.
        Duration Factor = 45 / 45 = 1.0.
        Normalized Score = (95 * 1.0 * 100) / 110 = 86.36%.
        """
        norm_score, raw_hr, df = HOPEScoreCalculator.calculate_hr_component(
            exercise_hr=180,
            rest_hr=85,
            max_hr=195,
            duration_minutes=45.0,
            target_duration_minutes=45.0
        )
        self.assertEqual(df, 1.0)
        self.assertEqual(raw_hr, 95.0)
        self.assertEqual(norm_score, 86.36)

    def test_equation_4_hybrid_person_4(self):
        """
        Test Eq 4 combining:
        IL-6 Score = 100.0, Norm HR Score = 86.36, alpha = 0.5, beta = 0.5.
        Final Hybrid HOPE = 0.5 * 100 + 0.5 * 86.36 = 93.18.
        """
        result = HOPEScoreCalculator.calculate_hybrid_hope(
            pre_il6=0.2,
            post_il6=5.5,
            exercise_hr=180,
            rest_hr=85,
            max_hr=195,
            duration_minutes=45.0,
            baseline_threshold=5.3,
            alpha=0.5,
            beta=0.5
        )
        self.assertEqual(result.final_hybrid_hope_score, 93.18)
        self.assertEqual(result.resilience_category, ResilienceCategory.OPTIMAL_ADAPTATION)
        self.assertEqual(result.il6_delta_pg_ml, 5.3)

    def test_custom_weight_pure_hr_proxy(self):
        """When IL-6 is unavailable or sensor disconnected (alpha=0, beta=1)."""
        result = HOPEScoreCalculator.calculate_hybrid_hope(
            pre_il6=0.0,
            post_il6=0.0,
            exercise_hr=180,
            rest_hr=85,
            max_hr=195,
            duration_minutes=45.0,
            alpha=0.0,
            beta=1.0
        )
        self.assertEqual(result.final_hybrid_hope_score, 86.36)
        self.assertEqual(result.hope_il6_component, 0.0)

    def test_edge_case_duration_scaling(self):
        """Test duration factor scaling down for shorter workouts (e.g. 22.5 mins = 0.5)."""
        norm_score, raw_hr, df = HOPEScoreCalculator.calculate_hr_component(
            exercise_hr=180,
            rest_hr=85,
            max_hr=195,
            duration_minutes=22.5,
            target_duration_minutes=45.0
        )
        self.assertEqual(df, 0.5)
        self.assertEqual(norm_score, 43.18)

    def test_request_model_integration(self):
        """Test calculate_from_request helper."""
        req = HOPECalculationRequest(
            pre_il6=0.2,
            post_il6=5.5,
            exercise_hr=160,
            rest_hr=70,
            max_hr=190,
            duration_minutes=45.0,
            alpha=0.5,
            beta=0.5
        )
        res = HOPEScoreCalculator.calculate_from_request(req)
        self.assertGreater(res.final_hybrid_hope_score, 0.0)
        self.assertLessEqual(res.final_hybrid_hope_score, 100.0)


if __name__ == "__main__":
    unittest.main()
