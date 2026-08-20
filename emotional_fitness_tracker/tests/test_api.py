"""
Unit tests for FastAPI endpoints.
"""

import unittest
from fastapi.testclient import TestClient
from emotional_fitness_tracker.app.main import app


class TestAPIEndpoints(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_api_status(self):
        res = self.client.get("/api/status")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "operational")
        self.assertIn("SRM Institute", data["institution"])

    def test_list_participants(self):
        res = self.client.get("/api/participants")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data["participants"]), 7)

    def test_get_participant_metrics(self):
        res = self.client.get("/api/participants/P4/metrics")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["participant"]["id"], "P4")
        self.assertIn("hope_calculation_details", data)

    def test_hope_calculate_endpoint(self):
        payload = {
            "pre_il6": 0.2,
            "post_il6": 5.5,
            "exercise_hr": 180,
            "rest_hr": 85,
            "max_hr": 195,
            "duration_minutes": 45.0,
            "alpha": 0.5,
            "beta": 0.5
        }
        res = self.client.post("/api/hope/calculate", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["final_hybrid_hope_score"], 93.18)

    def test_agent_chat_endpoint(self):
        payload = {
            "message": "Should I do a hard workout or recovery workout?",
            "participant_id": "P4"
        }
        res = self.client.post("/api/agent/chat", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("content", data)
        self.assertGreater(len(data["metrics_used"]), 0)

    def test_simulate_workout_endpoint(self):
        payload = {
            "participant_id": "P4",
            "activity_type": "Cycling",
            "duration_minutes": 50.0,
            "intensity": "high"
        }
        res = self.client.post("/api/simulate-workout", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("workout", data)
        self.assertEqual(data["workout"]["activity_type"], "Cycling")

    def test_sensor_toggle(self):
        res = self.client.post("/api/sensor/toggle-live?connect=true")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "connected")

        res_off = self.client.post("/api/sensor/toggle-live?connect=false")
        self.assertEqual(res_off.status_code, 200)
        self.assertEqual(res_off.json()["status"], "disconnected")


if __name__ == "__main__":
    unittest.main()
