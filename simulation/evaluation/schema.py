from pydantic import BaseModel

from simulation.enums import AlgorithmEnum


class EvaluationPolicySpecSchema(BaseModel):
    name: str
    algorithm: AlgorithmEnum
    model: str | None = None


class EvaluationMetricsSchema(BaseModel):
    generated_passengers: int | None = None
    delivered_passengers: int | None = None
    completion_rate: float | None = None
    passengers_waiting_at_end: int | None = None
    passengers_inside_at_end: int | None = None
    mean_waiting_time: float | None = None
    median_waiting_time: float | None = None
    p90_waiting_time: float | None = None
    max_waiting_time: float | None = None
    mean_journey_time: float | None = None
    median_journey_time: float | None = None
    p90_journey_time: float | None = None
    mean_travel_time: float | None = None
    mean_journey_time_per_floor: float | None = None
    total_reward: float | None = None
    steps_run: int | None = None
    terminated: bool | None = None
    truncated: bool | None = None
    end_reason: str | None = None


class EvaluationResultSchema(BaseModel):
    policy: EvaluationPolicySpecSchema
    metrics: EvaluationMetricsSchema
    seed: int | None = None


class EvaluationReportSchema(BaseModel):
    results: list[EvaluationResultSchema]
    scenario_file: str | None = None
    seeds: list[int] | None = None
