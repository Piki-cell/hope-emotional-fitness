"""
Data models for the Emotional Fitness Tracker based on:
'Performance Analysis of Exercise-Induced Myokine Response Using IL-6 Sensors and Heartbeat Detectors for Stress Monitoring'
"""

from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class DataSourceType(str, Enum):
    SIMULATED_PAPER_DATA = "simulated_paper_data"
    LIVE_BLE_SENSOR = "live_ble_sensor"
    SYNTHETIC_SIMULATOR = "synthetic_simulator"


class ActivityState(str, Enum):
    BEFORE_SLEEP = "before_sleep"
    AFTER_SLEEP = "after_sleep"
    BEFORE_BATH = "before_bath"
    AFTER_BATH = "after_bath"
    BEFORE_EATING = "before_eating"
    AFTER_EATING = "after_eating"
    BEFORE_EXERCISE = "before_exercise"
    AFTER_EXERCISE = "after_exercise"
    RESTING = "resting"
    WORKOUT = "workout"
    RECOVERY = "recovery"


class ResilienceCategory(str, Enum):
    OPTIMAL_ADAPTATION = "Optimal Molecular Adaptation"
    MODERATE_STIMULUS = "Moderate Resilience Stimulus"
    MILD_STIMULUS = "Mild Adaptation Stimulus"
    RECOVERY_RECOMMENDED = "Recovery Recommended"
    SUB_THRESHOLD = "Sub-Threshold Activity"


class BiomarkerReading(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    il6_concentration_pg_ml: float = Field(..., description="IL-6 concentration in pg/mL")
    sensor_id: str = "IL6-SWEAT-AU-01"
    is_simulated: bool = True
    confidence_score: float = Field(default=0.95, ge=0.0, le=1.0)
    electrode_type: str = "AuNP-modified carbon PET biosensor"
    measurement_phase: str = Field(default="post_workout", description="pre_workout, post_workout, resting")


class HeartRateReading(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    bpm: int = Field(..., ge=30, le=250, description="Heart rate in beats per minute")
    hrv_rmssd_ms: Optional[float] = Field(default=None, description="Root mean square of successive RR differences in ms")
    hrv_sdnn_ms: Optional[float] = Field(default=None, description="Standard deviation of NN intervals in ms")
    activity_state: ActivityState = ActivityState.RESTING
    is_simulated: bool = True


class SleepRecord(BaseModel):
    date: str
    total_sleep_hours: float
    deep_sleep_hours: float
    rem_sleep_hours: float
    light_sleep_hours: float
    sleep_efficiency_pct: float
    resting_hr_night_bpm: int
    hrv_night_avg_ms: float
    recovery_score: int = Field(..., ge=0, le=100, description="Overall recovery readiness score 0-100")
    is_simulated: bool = True


class WorkoutSession(BaseModel):
    id: str
    participant_id: str
    activity_type: str = Field(default="Running", description="Running, Cycling, HIIT, Strength, Swimming, Tennis")
    start_time: str
    end_time: str
    duration_minutes: float
    avg_hr_bpm: int
    max_hr_bpm: int
    resting_hr_bpm: int
    distance_km: float = 0.0
    calories_burned: int = 0
    pre_workout_il6_pg_ml: float = Field(default=0.2, description="Pre-exercise IL-6 in pg/mL")
    post_workout_il6_pg_ml: float = Field(default=5.5, description="Post-exercise IL-6 in pg/mL")
    pre_workout_hope_score: float = 0.0
    post_workout_hope_score: float = 0.0
    hybrid_hope_score: float = 0.0
    rpe_scale: int = Field(default=7, ge=1, le=10, description="Rate of Perceived Exertion")
    is_simulated: bool = True


class ParticipantProfile(BaseModel):
    id: str
    name: str
    age: int
    gender: str
    resting_hr_bpm: int
    max_hr_bpm: int
    baseline_threshold_pg_ml: float = Field(default=5.3, description="Reference delta for IL-6 normalizer (paper benchmark)")
    target_workout_duration_min: float = 45.0
    default_alpha: float = 0.5
    default_beta: float = 0.5
    paper_participant_index: Optional[int] = Field(default=None, description="Corresponding index from paper Table 1 (1 to 7)")
    heart_rates_by_activity: Optional[Dict[str, int]] = Field(default_factory=dict)


class HOPEScoreResult(BaseModel):
    hope_il6_component: float = Field(..., description="HOPE Score from IL-6 equation")
    hope_hr_raw: float = Field(..., description="Raw HR-based component")
    hope_hr_normalized: float = Field(..., description="Normalized HR HOPE Score component (0-100)")
    final_hybrid_hope_score: float = Field(..., description="Final combined HOPE Score (0-100 scale)")
    alpha_weight: float = 0.5
    beta_weight: float = 0.5
    duration_factor: float
    il6_delta_pg_ml: float
    resilience_category: ResilienceCategory
    interpretation: str
    is_simulated_data: bool = True
    formula_breakdown: Dict[str, Any] = Field(default_factory=dict)


class ToolCallRecord(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    output: Any


class AgentChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant' or 'system'")
    content: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    metrics_used: Optional[List[str]] = None
    reasoning_steps: Optional[List[str]] = None
    actionable_recommendation: Optional[str] = None
    tool_calls: Optional[List[ToolCallRecord]] = None
    disclaimer: Optional[str] = None


class UserChatRequest(BaseModel):
    message: str
    participant_id: str = "P4"
    session_id: Optional[str] = None


class HOPECalculationRequest(BaseModel):
    pre_il6: float = Field(default=0.2, ge=0.0, description="Pre-workout IL-6 in pg/mL")
    post_il6: float = Field(default=5.5, ge=0.0, description="Post-workout IL-6 in pg/mL")
    exercise_hr: int = Field(default=160, ge=40, le=240, description="Exercise HR in bpm")
    rest_hr: int = Field(default=70, ge=30, le=150, description="Resting HR in bpm")
    max_hr: int = Field(default=190, ge=100, le=240, description="Max HR in bpm")
    duration_minutes: float = Field(default=45.0, ge=1.0, description="Duration in minutes")
    target_duration_minutes: float = Field(default=45.0, ge=1.0, description="Target/reference duration in minutes")
    baseline_threshold: float = Field(default=5.3, ge=0.1, description="Baseline threshold delta pg/mL")
    alpha: float = Field(default=0.5, ge=0.0, le=1.0, description="Weight for IL-6 score")
    beta: float = Field(default=0.5, ge=0.0, le=1.0, description="Weight for HR score")


class SimulateWorkoutRequest(BaseModel):
    participant_id: str = "P4"
    activity_type: str = "Running"
    duration_minutes: float = 45.0
    intensity: str = "high"  # low, moderate, high, extreme
    pre_il6: Optional[float] = None
    custom_exercise_hr: Optional[int] = None
