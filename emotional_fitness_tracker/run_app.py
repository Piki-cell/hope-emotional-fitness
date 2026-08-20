"""
Launcher script for Emotional Fitness Tracker.
Starts the Uvicorn web server and opens the modern dashboard.
"""

import sys
import uvicorn

if __name__ == "__main__":
    print("=" * 70)
    print(" HOPE EMOTIONAL FITNESS TRACKER")
    print(" Based on: 'Performance Analysis of Exercise-Induced Myokine Response")
    print(" Using IL-6 Sensors and Heartbeat Detectors for Stress Monitoring'")
    print("=" * 70)
    print("Starting web server at http://127.0.0.1:8000 ...")
    uvicorn.run("emotional_fitness_tracker.app.main:app", host="127.0.0.1", port=8000, reload=True)
