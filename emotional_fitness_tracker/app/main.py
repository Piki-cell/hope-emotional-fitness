"""
FastAPI Web Application & API Gateway for Emotional Fitness Tracker.
"""

import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from emotional_fitness_tracker.core.models import (
    UserChatRequest,
    HOPECalculationRequest,
    SimulateWorkoutRequest,
    HOPEScoreResult,
    AgentChatMessage,
    ParticipantProfile
)
from emotional_fitness_tracker.core.data.paper_dataset import PaperDatasetBiometricSource
from emotional_fitness_tracker.core.data.sensor_gateway import LiveSensorGatewayStub
from emotional_fitness_tracker.core.hope_engine.calculator import HOPEScoreCalculator
from emotional_fitness_tracker.core.agent.agent import AIFitnessAgent


app = FastAPI(
    title="Emotional Fitness Tracker API",
    description="Research-Grounded AI-Powered Fitness & Resilience Monitoring",
    version="1.0.0"
)

# Enable CORS for local development and web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize data sources & intelligence layer
paper_data_source = PaperDatasetBiometricSource()
sensor_gateway = LiveSensorGatewayStub(fallback_dataset=paper_data_source)
agent = AIFitnessAgent(data_source=sensor_gateway)

# Static directory setup
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@app.get("/api/status")
async def get_system_status():
    """System health, active mode, and research metadata."""
    return {
        "status": "operational",
        "mode": "SIMULATED_DEMO_DATA" if not sensor_gateway.is_live_sensor else "LIVE_BLE_SENSOR",
        "paper_title": "Performance Analysis of Exercise-Induced Myokine Response Using IL-6 Sensors and Heartbeat Detectors for Stress Monitoring",
        "institution": "SRM Institute of Science and Technology",
        "biosensor_spec": "AuNP-modified carbon PET sweat sensor (0.2-100 pg/mL range, 12-bit ADC, BLE 5.0 @ 1Hz)",
        "live_sensor_connected": sensor_gateway.is_live_sensor
    }


@app.get("/api/participants")
async def list_participants():
    """Get all 7 participants from Table 1 of the paper."""
    profiles = sensor_gateway.get_participants()
    return {"participants": [p.model_dump() for p in profiles]}


@app.get("/api/participants/{participant_id}/metrics")
async def get_participant_metrics(participant_id: str):
    """Get complete current metrics bundle for active dashboard."""
    try:
        metrics = sensor_gateway.get_current_metrics(participant_id)
        return metrics
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Participant {participant_id} not found: {str(e)}")


@app.get("/api/participants/{participant_id}/workouts")
async def get_participant_workouts(participant_id: str, limit: int = 10):
    """Get workout history for a participant."""
    workouts = sensor_gateway.get_recent_workouts(participant_id, limit=limit)
    return {"workouts": [w.model_dump() for w in workouts]}


@app.get("/api/participants/{participant_id}/sleep")
async def get_participant_sleep(participant_id: str, days: int = 7):
    """Get sleep history for a participant."""
    sleep = sensor_gateway.get_sleep_data(participant_id, days=days)
    return {"sleep_records": [s.model_dump() for s in sleep]}


@app.get("/api/participants/{participant_id}/hr-stream")
async def get_participant_hr_stream(participant_id: str):
    """Get heart rate multi-activity history (Table 1)."""
    hr_readings = sensor_gateway.get_hr_data(participant_id)
    return {"hr_readings": [r.model_dump() for r in hr_readings]}


@app.post("/api/hope/calculate", response_model=HOPEScoreResult)
async def calculate_hope_score(req: HOPECalculationRequest):
    """
    Deterministic HOPE calculation endpoint using pure equations (1) - (4).
    """
    result = HOPEScoreCalculator.calculate_from_request(req)
    return result


@app.post("/api/agent/chat", response_model=AgentChatMessage)
async def chat_with_agent(req: UserChatRequest):
    """
    Ask the AI Fitness Agent a natural language question.
    Agent retrieves structured data, executes HOPE formulas, and returns reasoning.
    """
    response = agent.process_message(req)
    return response


@app.post("/api/simulate-workout")
async def simulate_workout(req: SimulateWorkoutRequest):
    """
    Simulate a new workout session for a participant with custom parameters.
    Generates new IL-6 and HR dynamics and runs HOPE calculation.
    """
    workout = sensor_gateway.simulate_workout(req)
    return {"workout": workout.model_dump(), "message": "Workout session simulated and added to history."}


@app.post("/api/sensor/toggle-live")
async def toggle_live_sensor(connect: bool = True):
    """Toggle simulation mode vs live BLE hardware stub."""
    if connect:
        info = sensor_gateway.connect_ble_device()
        return {"status": "connected", "details": info}
    else:
        sensor_gateway.disconnect_ble_device()
        return {"status": "disconnected", "mode": "SIMULATED_DEMO_DATA"}


# Mount static assets directory
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    async def serve_index():
        return FileResponse(STATIC_DIR / "index.html")
