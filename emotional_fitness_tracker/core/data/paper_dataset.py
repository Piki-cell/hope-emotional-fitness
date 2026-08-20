"""
Research Paper Dataset & In-Memory Simulated Biometric Provider.

Accurately models:
1. Table 1 Pulse Rate measurements across 7 participants (Before/After Sleep, Eating, Bathing, Pre/Post Exercise).
2. Exercise-induced IL-6 sweat biomarker dynamics (0.2 -> 5.5 pg/mL).
3. Longitudinal multi-day exercise, sleep, and recovery data for realistic simulation.
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from emotional_fitness_tracker.core.models import (
    BiomarkerReading,
    HeartRateReading,
    SleepRecord,
    WorkoutSession,
    ParticipantProfile,
    SimulateWorkoutRequest,
    DataSourceType,
    ActivityState
)
from emotional_fitness_tracker.core.data.base import BaseBiometricSource
from emotional_fitness_tracker.core.hope_engine.calculator import HOPEScoreCalculator


class PaperDatasetBiometricSource(BaseBiometricSource):
    """
    Concrete data source initialized with research paper data.
    All data is clearly marked as simulated/demo data.
    """

    def __init__(self):
        self._source_type = DataSourceType.SIMULATED_PAPER_DATA
        self._participants: Dict[str, ParticipantProfile] = {}
        self._workouts: Dict[str, List[WorkoutSession]] = {}
        self._sleep_records: Dict[str, List[SleepRecord]] = {}
        self._hr_history: Dict[str, List[HeartRateReading]] = {}
        self._il6_history: Dict[str, List[BiomarkerReading]] = {}
        self._initialize_paper_data()

    @property
    def source_type(self) -> DataSourceType:
        return self._source_type

    @property
    def is_live_sensor(self) -> bool:
        return False

    def _initialize_paper_data(self):
        """Initialize data for the 7 participants from Table 1 of the paper."""
        paper_table_1 = [
            {
                "id": "P1", "name": "Participant 1 (Person 1)", "age": 23, "gender": "Male",
                "before_sleep": 82, "after_sleep": 72, "before_bath": 78, "after_bath": 92,
                "before_eating": 74, "after_eating": 85, "before_exercise": 92, "after_exercise": 122,
                "resting_hr": 72, "max_hr": 185, "paper_index": 1
            },
            {
                "id": "P2", "name": "Participant 2 (Person 2)", "age": 26, "gender": "Female",
                "before_sleep": 57, "after_sleep": 50, "before_bath": 56, "after_bath": 65,
                "before_eating": 70, "after_eating": 75, "before_exercise": 65, "after_exercise": 80,
                "resting_hr": 50, "max_hr": 175, "paper_index": 2
            },
            {
                "id": "P3", "name": "Participant 3 (Person 3)", "age": 22, "gender": "Male",
                "before_sleep": 65, "after_sleep": 53, "before_bath": 58, "after_bath": 75,
                "before_eating": 70, "after_eating": 90, "before_exercise": 113, "after_exercise": 160,
                "resting_hr": 53, "max_hr": 190, "paper_index": 3
            },
            {
                "id": "P4", "name": "Participant 4 (Person 4 - Paper Primary)", "age": 24, "gender": "Male",
                "before_sleep": 90, "after_sleep": 85, "before_bath": 80, "after_bath": 97,
                "before_eating": 90, "after_eating": 110, "before_exercise": 90, "after_exercise": 180,
                "resting_hr": 85, "max_hr": 195, "paper_index": 4
            },
            {
                "id": "P5", "name": "Participant 5 (Person 5)", "age": 25, "gender": "Female",
                "before_sleep": 75, "after_sleep": 68, "before_bath": 80, "after_bath": 87,
                "before_eating": 74, "after_eating": 85, "before_exercise": 90, "after_exercise": 96,
                "resting_hr": 68, "max_hr": 180, "paper_index": 5
            },
            {
                "id": "P6", "name": "Participant 6 (Person 6)", "age": 23, "gender": "Female",
                "before_sleep": 90, "after_sleep": 80, "before_bath": 96, "after_bath": 100,
                "before_eating": 86, "after_eating": 95, "before_exercise": 98, "after_exercise": 110,
                "resting_hr": 80, "max_hr": 185, "paper_index": 6
            },
            {
                "id": "P7", "name": "Participant 7 (Person 7)", "age": 27, "gender": "Male",
                "before_sleep": 66, "after_sleep": 54, "before_bath": 70, "after_bath": 74,
                "before_eating": 75, "after_eating": 80, "before_exercise": 77, "after_exercise": 89,
                "resting_hr": 54, "max_hr": 175, "paper_index": 7
            }
        ]

        now = datetime.now()

        for item in paper_table_1:
            pid = item["id"]
            activities_dict = {
                "before_sleep": item["before_sleep"],
                "after_sleep": item["after_sleep"],
                "before_bath": item["before_bath"],
                "after_bath": item["after_bath"],
                "before_eating": item["before_eating"],
                "after_eating": item["after_eating"],
                "before_exercise": item["before_exercise"],
                "after_exercise": item["after_exercise"]
            }

            profile = ParticipantProfile(
                id=pid,
                name=item["name"],
                age=item["age"],
                gender=item["gender"],
                resting_hr_bpm=item["resting_hr"],
                max_hr_bpm=item["max_hr"],
                baseline_threshold_pg_ml=5.3,
                target_workout_duration_min=45.0,
                default_alpha=0.5,
                default_beta=0.5,
                paper_participant_index=item["paper_index"],
                heart_rates_by_activity=activities_dict
            )
            self._participants[pid] = profile

            # Generate realistic multi-day history
            self._workouts[pid] = self._generate_sample_workouts(profile, now)
            self._sleep_records[pid] = self._generate_sample_sleep(profile, now)
            self._hr_history[pid] = self._generate_sample_hr_stream(profile, now)
            self._il6_history[pid] = self._generate_sample_il6_history(profile, now)

    def _generate_sample_workouts(self, p: ParticipantProfile, base_time: datetime) -> List[WorkoutSession]:
        """Create 5 realistic past workout sessions reflecting paper response."""
        workouts = []
        sports = [
            ("Running", 45.0, 5.8, 480, 0.20, 5.50, p.heart_rates_by_activity.get("after_exercise", 160)),
            ("Cycling", 50.0, 18.2, 520, 0.22, 5.35, int(p.heart_rates_by_activity.get("after_exercise", 160) * 0.95)),
            ("HIIT Training", 35.0, 0.0, 410, 0.18, 5.65, int(p.heart_rates_by_activity.get("after_exercise", 160) * 1.02)),
            ("Strength / Circuit", 40.0, 0.0, 360, 0.25, 4.80, int(p.heart_rates_by_activity.get("after_exercise", 160) * 0.88)),
            ("Tempo Run", 45.0, 6.2, 510, 0.21, 5.45, p.heart_rates_by_activity.get("after_exercise", 160))
        ]

        for i, (sport, dur, dist, cals, pre_il6, post_il6, ex_hr) in enumerate(sports):
            session_time = base_time - timedelta(days=i, hours=2 + i)
            start_str = session_time.strftime("%Y-%m-%d %H:%M")
            end_str = (session_time + timedelta(minutes=dur)).strftime("%Y-%m-%d %H:%M")

            # Pre-workout HOPE: before exercise, resting state
            pre_hope = HOPEScoreCalculator.calculate_hybrid_hope(
                pre_il6=pre_il6,
                post_il6=pre_il6 + 0.05,
                exercise_hr=p.heart_rates_by_activity.get("before_exercise", p.resting_hr_bpm + 10),
                rest_hr=p.resting_hr_bpm,
                max_hr=p.max_hr_bpm,
                duration_minutes=5.0,
                target_duration_minutes=45.0
            ).final_hybrid_hope_score

            # Post-workout HOPE: actual exercise response
            post_calc = HOPEScoreCalculator.calculate_hybrid_hope(
                pre_il6=pre_il6,
                post_il6=post_il6,
                exercise_hr=ex_hr,
                rest_hr=p.resting_hr_bpm,
                max_hr=p.max_hr_bpm,
                duration_minutes=dur,
                target_duration_minutes=p.target_workout_duration_min,
                alpha=p.default_alpha,
                beta=p.default_beta
            )

            w = WorkoutSession(
                id=f"W-{p.id}-{i+1}",
                participant_id=p.id,
                activity_type=sport,
                start_time=start_str,
                end_time=end_str,
                duration_minutes=dur,
                avg_hr_bpm=ex_hr,
                max_hr_bpm=min(p.max_hr_bpm, ex_hr + 8),
                resting_hr_bpm=p.resting_hr_bpm,
                distance_km=dist,
                calories_burned=cals,
                pre_workout_il6_pg_ml=pre_il6,
                post_workout_il6_pg_ml=post_il6,
                pre_workout_hope_score=round(pre_hope, 1),
                post_workout_hope_score=round(post_calc.final_hybrid_hope_score, 1),
                hybrid_hope_score=round(post_calc.final_hybrid_hope_score, 1),
                rpe_scale=8 if i == 0 else 7,
                is_simulated=True
            )
            workouts.append(w)

        return workouts

    def _generate_sample_sleep(self, p: ParticipantProfile, base_time: datetime) -> List[SleepRecord]:
        """Generate 7 days of sleep metrics."""
        sleep_records = []
        for d in range(7):
            day_date = (base_time - timedelta(days=d)).strftime("%Y-%m-%d")
            total = 7.5 + (0.3 if d % 2 == 0 else -0.4)
            deep = round(total * 0.22, 1)
            rem = round(total * 0.24, 1)
            light = round(total - deep - rem, 1)
            recovery_score = int(82 + (6 if d % 3 == 0 else -5) - (p.paper_participant_index or 0) * 1.5)
            recovery_score = max(50, min(96, recovery_score))

            s = SleepRecord(
                date=day_date,
                total_sleep_hours=round(total, 1),
                deep_sleep_hours=deep,
                rem_sleep_hours=rem,
                light_sleep_hours=light,
                sleep_efficiency_pct=88.5 + (d % 3),
                resting_hr_night_bpm=p.heart_rates_by_activity.get("after_sleep", p.resting_hr_bpm),
                hrv_night_avg_ms=round(58.0 + (d * 2.1) - (p.resting_hr_bpm * 0.2), 1),
                recovery_score=recovery_score,
                is_simulated=True
            )
            sleep_records.append(s)
        return sleep_records

    def _generate_sample_hr_stream(self, p: ParticipantProfile, base_time: datetime) -> List[HeartRateReading]:
        """Generate heart rate points matching the paper's multi-activity states."""
        readings = []
        table = p.heart_rates_by_activity or {}

        activity_sequence = [
            (ActivityState.AFTER_SLEEP, table.get("after_sleep", p.resting_hr_bpm), 12),
            (ActivityState.BEFORE_BATH, table.get("before_bath", p.resting_hr_bpm + 5), 10),
            (ActivityState.AFTER_BATH, table.get("after_bath", p.resting_hr_bpm + 15), 8),
            (ActivityState.BEFORE_EATING, table.get("before_eating", p.resting_hr_bpm + 4), 6),
            (ActivityState.AFTER_EATING, table.get("after_eating", p.resting_hr_bpm + 18), 5),
            (ActivityState.BEFORE_EXERCISE, table.get("before_exercise", p.resting_hr_bpm + 10), 3),
            (ActivityState.WORKOUT, table.get("after_exercise", p.max_hr_bpm - 15), 2),
            (ActivityState.AFTER_EXERCISE, int((table.get("after_exercise", 140) + p.resting_hr_bpm) / 2), 1),
            (ActivityState.BEFORE_SLEEP, table.get("before_sleep", p.resting_hr_bpm + 8), 0)
        ]

        for state, bpm, hours_ago in activity_sequence:
            t = (base_time - timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S")
            hrv = round(max(25.0, 110.0 - (bpm * 0.55)), 1)
            readings.append(HeartRateReading(
                timestamp=t,
                bpm=bpm,
                hrv_rmssd_ms=hrv,
                hrv_sdnn_ms=round(hrv * 1.3, 1),
                activity_state=state,
                is_simulated=True
            ))

        return readings

    def _generate_sample_il6_history(self, p: ParticipantProfile, base_time: datetime) -> List[BiomarkerReading]:
        """Generate recent IL-6 readings (pre and post workouts)."""
        readings = []
        for day in range(5):
            t_pre = (base_time - timedelta(days=day, hours=3)).strftime("%Y-%m-%d %H:%M:%S")
            t_post = (base_time - timedelta(days=day, hours=2)).strftime("%Y-%m-%d %H:%M:%S")

            # Pre-workout sample
            readings.append(BiomarkerReading(
                timestamp=t_pre,
                il6_concentration_pg_ml=round(0.20 + (day * 0.01), 2),
                confidence_score=0.96,
                measurement_phase="pre_workout",
                is_simulated=True
            ))

            # Post-workout sample
            readings.append(BiomarkerReading(
                timestamp=t_post,
                il6_concentration_pg_ml=round(5.50 - (day * 0.12), 2),
                confidence_score=0.94,
                measurement_phase="post_workout",
                is_simulated=True
            ))

        return readings

    def get_participants(self) -> List[ParticipantProfile]:
        return list(self._participants.values())

    def get_participant(self, participant_id: str) -> Optional[ParticipantProfile]:
        return self._participants.get(participant_id)

    def get_current_metrics(self, participant_id: str) -> Dict[str, Any]:
        p = self.get_participant(participant_id)
        if not p:
            p = list(self._participants.values())[0]

        recent_workouts = self.get_recent_workouts(p.id, limit=1)
        latest_workout = recent_workouts[0] if recent_workouts else None
        latest_sleep = self.get_sleep_data(p.id, days=1)[0]
        hr_stream = self.get_hr_data(p.id, timeframe="24h")
        current_hr_reading = hr_stream[-1] if hr_stream else None

        # Calculate current live HOPE score
        if latest_workout:
            hope_result = HOPEScoreCalculator.calculate_hybrid_hope(
                pre_il6=latest_workout.pre_workout_il6_pg_ml,
                post_il6=latest_workout.post_workout_il6_pg_ml,
                exercise_hr=latest_workout.avg_hr_bpm,
                rest_hr=p.resting_hr_bpm,
                max_hr=p.max_hr_bpm,
                duration_minutes=latest_workout.duration_minutes,
                target_duration_minutes=p.target_workout_duration_min,
                alpha=p.default_alpha,
                beta=p.default_beta
            )
        else:
            hope_result = HOPEScoreCalculator.calculate_hybrid_hope(
                pre_il6=0.2,
                post_il6=5.5,
                exercise_hr=p.heart_rates_by_activity.get("after_exercise", 160),
                rest_hr=p.resting_hr_bpm,
                max_hr=p.max_hr_bpm
            )

        return {
            "participant": p.model_dump(),
            "data_source": "SIMULATED_DEMO_DATA (Paper Dataset)",
            "is_simulated": True,
            "current_hope_score": hope_result.final_hybrid_hope_score,
            "pre_workout_hope_score": latest_workout.pre_workout_hope_score if latest_workout else 12.0,
            "post_workout_hope_score": hope_result.final_hybrid_hope_score,
            "hope_calculation_details": hope_result.model_dump(),
            "heart_rate": {
                "current_bpm": current_hr_reading.bpm if current_hr_reading else p.resting_hr_bpm,
                "resting_bpm": p.resting_hr_bpm,
                "max_bpm": p.max_hr_bpm,
                "exercise_peak_bpm": p.heart_rates_by_activity.get("after_exercise", 160),
                "hrv_rmssd_ms": current_hr_reading.hrv_rmssd_ms if current_hr_reading else 62.0,
                "activity_breakdown": p.heart_rates_by_activity
            },
            "biomarker_il6": {
                "pre_workout_pg_ml": latest_workout.pre_workout_il6_pg_ml if latest_workout else 0.2,
                "post_workout_pg_ml": latest_workout.post_workout_il6_pg_ml if latest_workout else 5.5,
                "delta_pg_ml": round((latest_workout.post_workout_il6_pg_ml - latest_workout.pre_workout_il6_pg_ml) if latest_workout else 5.3, 3),
                "sensor_type": "AuNP-modified carbon PET electrochemical biosensor (0.2-100 pg/mL range)",
                "status": "Simulated Paper Benchmark Response"
            },
            "sleep_and_recovery": {
                "recovery_score": latest_sleep.recovery_score,
                "total_sleep_hours": latest_sleep.total_sleep_hours,
                "deep_sleep_hours": latest_sleep.deep_sleep_hours,
                "rem_sleep_hours": latest_sleep.rem_sleep_hours,
                "sleep_efficiency_pct": latest_sleep.sleep_efficiency_pct,
                "readiness_status": "Primed for high-stimulus training" if latest_sleep.recovery_score >= 80 else "Moderate readiness"
            },
            "latest_workout": latest_workout.model_dump() if latest_workout else None,
            "summary_stats_7d": {
                "total_workouts": len(self._workouts.get(p.id, [])),
                "total_calories": sum(w.calories_burned for w in self._workouts.get(p.id, [])),
                "total_distance_km": round(sum(w.distance_km for w in self._workouts.get(p.id, [])), 1),
                "avg_hope_score": round(sum(w.hybrid_hope_score for w in self._workouts.get(p.id, [])) / max(1, len(self._workouts.get(p.id, []))), 1)
            }
        }

    def get_recent_workouts(self, participant_id: str, limit: int = 5) -> List[WorkoutSession]:
        workouts = self._workouts.get(participant_id, [])
        return workouts[:limit]

    def get_sleep_data(self, participant_id: str, days: int = 7) -> List[SleepRecord]:
        records = self._sleep_records.get(participant_id, [])
        return records[:days]

    def get_hr_data(self, participant_id: str, timeframe: str = "24h") -> List[HeartRateReading]:
        return self._hr_history.get(participant_id, [])

    def get_hrv_data(self, participant_id: str, timeframe: str = "7d") -> Dict[str, Any]:
        p = self.get_participant(participant_id)
        readings = self.get_hr_data(participant_id)
        hrv_values = [r.hrv_rmssd_ms for r in readings if r.hrv_rmssd_ms is not None]
        avg_hrv = round(sum(hrv_values) / max(1, len(hrv_values)), 1) if hrv_values else 60.0
        return {
            "participant_id": participant_id,
            "avg_hrv_rmssd_ms": avg_hrv,
            "hrv_status": "High (Strong Parasympathetic Activity)" if avg_hrv > 55 else "Moderate",
            "historical_points": [{"timestamp": r.timestamp, "rmssd": r.hrv_rmssd_ms, "activity": r.activity_state} for r in readings]
        }

    def get_il6_data(self, participant_id: str, timeframe: str = "7d") -> List[BiomarkerReading]:
        return self._il6_history.get(participant_id, [])

    def simulate_workout(self, req: SimulateWorkoutRequest) -> WorkoutSession:
        p = self.get_participant(req.participant_id)
        if not p:
            p = list(self._participants.values())[0]

        # Calculate exercise HR based on requested intensity
        intensity_hr_map = {
            "low": p.resting_hr_bpm + int(0.40 * (p.max_hr_bpm - p.resting_hr_bpm)),
            "moderate": p.resting_hr_bpm + int(0.65 * (p.max_hr_bpm - p.resting_hr_bpm)),
            "high": p.heart_rates_by_activity.get("after_exercise", p.resting_hr_bpm + int(0.85 * (p.max_hr_bpm - p.resting_hr_bpm))),
            "extreme": p.max_hr_bpm - 4
        }
        exercise_hr = req.custom_exercise_hr or intensity_hr_map.get(req.intensity.lower(), intensity_hr_map["high"])

        # IL-6 dynamics based on intensity and duration
        pre_il6 = req.pre_il6 if req.pre_il6 is not None else 0.20
        intensity_il6_gain = {
            "low": 1.5,
            "moderate": 3.2,
            "high": 5.3,  # Paper benchmark
            "extreme": 7.5
        }
        duration_mult = min(1.3, max(0.5, req.duration_minutes / 45.0))
        delta = intensity_il6_gain.get(req.intensity.lower(), 5.3) * duration_mult
        post_il6 = round(pre_il6 + delta, 2)

        # Distance & Calories estimation
        dist_per_min = {"Running": 0.13, "Cycling": 0.36, "Swimming": 0.04, "HIIT Training": 0.0, "Strength": 0.0}
        cal_per_min = {"Running": 11.5, "Cycling": 10.2, "Swimming": 12.0, "HIIT Training": 13.0, "Strength": 9.0}

        dist = round(dist_per_min.get(req.activity_type, 0.10) * req.duration_minutes, 1)
        cals = int(cal_per_min.get(req.activity_type, 10.0) * req.duration_minutes)

        now = datetime.now()
        start_str = (now - timedelta(minutes=req.duration_minutes)).strftime("%Y-%m-%d %H:%M")
        end_str = now.strftime("%Y-%m-%d %H:%M")

        # Run HOPE Score engine
        hope_res = HOPEScoreCalculator.calculate_hybrid_hope(
            pre_il6=pre_il6,
            post_il6=post_il6,
            exercise_hr=exercise_hr,
            rest_hr=p.resting_hr_bpm,
            max_hr=p.max_hr_bpm,
            duration_minutes=req.duration_minutes,
            target_duration_minutes=p.target_workout_duration_min,
            alpha=p.default_alpha,
            beta=p.default_beta
        )

        workout = WorkoutSession(
            id=f"W-{p.id}-SIM-{random.randint(1000, 9999)}",
            participant_id=p.id,
            activity_type=req.activity_type,
            start_time=start_str,
            end_time=end_str,
            duration_minutes=req.duration_minutes,
            avg_hr_bpm=exercise_hr,
            max_hr_bpm=min(p.max_hr_bpm, exercise_hr + 6),
            resting_hr_bpm=p.resting_hr_bpm,
            distance_km=dist,
            calories_burned=cals,
            pre_workout_il6_pg_ml=pre_il6,
            post_workout_il6_pg_ml=post_il6,
            pre_workout_hope_score=15.0,
            post_workout_hope_score=hope_res.final_hybrid_hope_score,
            hybrid_hope_score=hope_res.final_hybrid_hope_score,
            rpe_scale=8 if req.intensity == "high" else (9 if req.intensity == "extreme" else 6),
            is_simulated=True
        )

        # Prepend to history
        if p.id in self._workouts:
            self._workouts[p.id].insert(0, workout)
        else:
            self._workouts[p.id] = [workout]

        # Add to IL-6 history
        self._il6_history[p.id].insert(0, BiomarkerReading(
            timestamp=end_str,
            il6_concentration_pg_ml=post_il6,
            measurement_phase="post_workout",
            is_simulated=True
        ))

        return workout
