"""
Unit tests for AI Fitness Agent tool implementations.
"""

import unittest
from emotional_fitness_tracker.core.data.paper_dataset import PaperDatasetBiometricSource
from emotional_fitness_tracker.core.agent.tools import AgentToolRegistry
from emotional_fitness_tracker.core.agent.agent import AIFitnessAgent
from emotional_fitness_tracker.core.models import UserChatRequest


class TestAgentTools(unittest.TestCase):

    def setUp(self):
        self.source = PaperDatasetBiometricSource()
        self.registry = AgentToolRegistry(self.source)
        self.agent = AIFitnessAgent(self.source)

    def test_tool_get_current_metrics(self):
        metrics = self.registry.get_current_metrics("P4")
        self.assertEqual(metrics["participant"]["id"], "P4")
        self.assertIn("current_hope_score", metrics)
        self.assertIn("biomarker_il6", metrics)
        self.assertIn("heart_rate", metrics)

    def test_tool_get_recent_workouts(self):
        workouts = self.registry.get_recent_workouts("P4", limit=3)
        self.assertGreaterEqual(len(workouts), 1)
        self.assertIn("hybrid_hope_score", workouts[0])

    def test_tool_get_sleep_data(self):
        sleep = self.registry.get_sleep_data("P4", days=5)
        self.assertEqual(len(sleep), 5)
        self.assertIn("recovery_score", sleep[0])

    def test_tool_get_hr_data(self):
        hr = self.registry.get_hr_data("P4")
        self.assertGreaterEqual(len(hr), 1)

    def test_tool_get_hrv_data(self):
        hrv = self.registry.get_hrv_data("P4")
        self.assertIn("avg_hrv_rmssd_ms", hrv)

    def test_tool_get_il6_data(self):
        il6 = self.registry.get_il6_data("P4")
        self.assertGreaterEqual(len(il6), 1)

    def test_tool_calculate_hope_score(self):
        calc = self.registry.calculate_hope_score(
            pre_il6=0.2,
            post_il6=5.5,
            exercise_hr=180,
            rest_hr=85,
            max_hr=195,
            duration_minutes=45.0
        )
        self.assertEqual(calc["final_hybrid_hope_score"], 93.18)

    def test_tool_get_hope_history(self):
        hist = self.registry.get_hope_history("P4", days=5)
        self.assertIn("weekly_avg_hope_score", hist)
        self.assertGreater(hist["weekly_avg_hope_score"], 0.0)

    def test_tool_analyze_recovery(self):
        rec = self.registry.analyze_recovery("P4")
        self.assertIn("readiness_level", rec)
        self.assertIn("recovery_score_0_100", rec)

    def test_tool_recommend_workout(self):
        rec = self.registry.recommend_workout("P4")
        self.assertIn("recommended_activity", rec)
        self.assertIn("target_heart_rate_zone", rec)

    def test_agent_process_workout_query(self):
        req = UserChatRequest(message="Should I work out today?", participant_id="P4")
        resp = self.agent.process_message(req)
        self.assertIsNotNone(resp.content)
        self.assertGreater(len(resp.metrics_used), 0)
        self.assertGreater(len(resp.reasoning_steps), 0)
        self.assertIsNotNone(resp.actionable_recommendation)
        self.assertIn("Medical Disclaimer", resp.disclaimer)

    def test_agent_process_hope_score_query(self):
        req = UserChatRequest(message="Explain my HOPE score in simple language", participant_id="P4")
        resp = self.agent.process_message(req)
        self.assertIn("HOPE Score", resp.content)
        self.assertGreater(len(resp.tool_calls), 0)


if __name__ == "__main__":
    unittest.main()
