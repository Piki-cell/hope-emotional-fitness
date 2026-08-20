"""
Base biometric source abstraction.
Defines the clean boundary between data ingestion (Simulated vs Live BLE/Sensor) and the rest of the system.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from emotional_fitness_tracker.core.models import (
    BiomarkerReading,
    HeartRateReading,
    SleepRecord,
    WorkoutSession,
    ParticipantProfile,
    SimulateWorkoutRequest,
    DataSourceType
)


class BaseBiometricSource(ABC):
    """
    Abstract base interface for all biometric data providers.
    Both simulated paper dataset and future live BLE/electrochemical hardware will implement this.
    """

    @property
    @abstractmethod
    def source_type(self) -> DataSourceType:
        pass

    @property
    @abstractmethod
    def is_live_sensor(self) -> bool:
        pass

    @abstractmethod
    def get_participants(self) -> List[ParticipantProfile]:
        pass

    @abstractmethod
    def get_participant(self, participant_id: str) -> Optional[ParticipantProfile]:
        pass

    @abstractmethod
    def get_current_metrics(self, participant_id: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_recent_workouts(self, participant_id: str, limit: int = 5) -> List[WorkoutSession]:
        pass

    @abstractmethod
    def get_sleep_data(self, participant_id: str, days: int = 7) -> List[SleepRecord]:
        pass

    @abstractmethod
    def get_hr_data(self, participant_id: str, timeframe: str = "24h") -> List[HeartRateReading]:
        pass

    @abstractmethod
    def get_hrv_data(self, participant_id: str, timeframe: str = "7d") -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_il6_data(self, participant_id: str, timeframe: str = "7d") -> List[BiomarkerReading]:
        pass

    @abstractmethod
    def simulate_workout(self, req: SimulateWorkoutRequest) -> WorkoutSession:
        pass
