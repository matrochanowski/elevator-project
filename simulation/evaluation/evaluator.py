import csv
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, cast

import numpy as np

from simulation.core.elevator_system import ElevatorSystem
from simulation.engine.simulation_session import SimulationSession
from simulation.engine.traffic_generator import SCENARIO_DIR
from simulation.enums import AlgorithmEnum, TrafficGeneratorEnum, FromFileParams
from simulation.evaluation.schema import (
    EvaluationMetricsSchema,
    EvaluationPolicySpecSchema,
    EvaluationReportSchema,
    EvaluationResultSchema,
)
from simulation.schema import ConfigSchema


DEFAULT_BASELINE_ALGORITHMS = (
    AlgorithmEnum.NEAREST_CAR,
    AlgorithmEnum.COLLECTIVE_CONTROL,
)
PolicyCallable = Callable[[ElevatorSystem], list[str]]


def evaluate_policies(
    base_config: ConfigSchema | dict,
    policies: Sequence[EvaluationPolicySpecSchema] | None = None,
    baseline_algorithms: Sequence[AlgorithmEnum] = DEFAULT_BASELINE_ALGORITHMS,
    scenario_file: str | None = None,
    seeds: Sequence[int] | None = None,
    steps: int | None = None,
    include_baselines: bool = True,
    pretty_print: bool = False,
) -> EvaluationReportSchema:
    cfg = base_config if isinstance(base_config, ConfigSchema) else ConfigSchema.model_validate(base_config)
    policy_specs = _build_policy_specs(
        policies=policies,
        baseline_algorithms=baseline_algorithms,
        include_baselines=include_baselines,
    )
    evaluation_seeds = list(seeds) if seeds is not None else [None]
    generated_passengers = _count_scenario_passengers(scenario_file, max_steps=steps or cfg.steps)

    results = []
    for seed in evaluation_seeds:
        eval_cfg = _build_evaluation_config(
            cfg=cfg,
            scenario_file=scenario_file,
            seed=seed,
            steps=steps,
        )
        for policy_spec in policy_specs:
            results.append(
                _evaluate_single_policy(
                    cfg=eval_cfg,
                    policy_spec=policy_spec,
                    seed=seed,
                    generated_passengers=generated_passengers,
                )
            )

    report = EvaluationReportSchema(
        results=results,
        scenario_file=scenario_file,
        seeds=[seed for seed in evaluation_seeds if seed is not None] or None,
    )

    if pretty_print:
        print_evaluation_report(report)

    return report


def print_evaluation_report(report: EvaluationReportSchema) -> None:
    headers = [
        "policy",
        "seed",
        "delivered",
        "completion",
        "waiting",
        "inside",
        "mean_wait",
        "p90_wait",
        "mean_journey",
        "reward",
        "steps",
        "end",
    ]
    rows = []

    for result in report.results:
        metrics = result.metrics
        rows.append([
            result.policy.name,
            _format_value(result.seed),
            _format_ratio(metrics.delivered_passengers, metrics.generated_passengers),
            _format_percent(metrics.completion_rate),
            _format_value(metrics.passengers_waiting_at_end),
            _format_value(metrics.passengers_inside_at_end),
            _format_float(metrics.mean_waiting_time),
            _format_float(metrics.p90_waiting_time),
            _format_float(metrics.mean_journey_time),
            _format_float(metrics.total_reward),
            _format_value(metrics.steps_run),
            _format_value(metrics.end_reason),
        ])

    widths = [
        max(len(str(row[index])) for row in [headers, *rows])
        for index in range(len(headers))
    ]

    title = "Evaluation results"
    if report.scenario_file:
        title += f" | scenario: {report.scenario_file}"
    if report.seeds:
        title += f" | seeds: {', '.join(str(seed) for seed in report.seeds)}"

    print()
    print(title)
    print("=" * len(title))
    print(_format_row(headers, widths))
    print(_format_row(["-" * width for width in widths], widths))
    for row in rows:
        print(_format_row(row, widths))
    print()


def _build_policy_specs(
    policies: Sequence[EvaluationPolicySpecSchema] | None,
    baseline_algorithms: Sequence[AlgorithmEnum],
    include_baselines: bool,
) -> list[EvaluationPolicySpecSchema]:
    specs = list(policies or [])

    if include_baselines:
        existing = {
            (spec.algorithm, spec.model)
            for spec in specs
        }
        for algorithm in baseline_algorithms:
            key = (algorithm, None)
            if key not in existing:
                specs.append(
                    EvaluationPolicySpecSchema(
                        name=algorithm.value,
                        algorithm=algorithm,
                    )
                )
                existing.add(key)

    if not specs:
        raise ValueError("At least one evaluation policy or baseline is required.")

    return specs


def _build_evaluation_config(
    cfg: ConfigSchema,
    scenario_file: str | None,
    seed: int | None,
    steps: int | None,
) -> ConfigSchema:
    updates: dict[str, Any] = {
        "visualisation": False,
    }

    if steps is not None:
        updates["steps"] = steps

    traffic = cfg.traffic
    if scenario_file is not None:
        traffic = traffic.model_copy(update={
            "generator_type": TrafficGeneratorEnum.FROM_FILE,
            "from_file_params": FromFileParams(filename=scenario_file),
        })
    elif seed is not None:
        traffic = traffic.model_copy(update={"seed": seed})

    updates["traffic"] = traffic
    return cfg.model_copy(update=updates)


def _evaluate_single_policy(
    cfg: ConfigSchema,
    policy_spec: EvaluationPolicySpecSchema,
    seed: int | None,
    generated_passengers: int | None,
) -> EvaluationResultSchema:
    if policy_spec.algorithm.needs_model and not policy_spec.model:
        raise ValueError(f"Policy '{policy_spec.name}' requires a model filename.")

    policy = policy_spec.algorithm.get_controller(model=policy_spec.model)
    if not callable(policy):
        raise ValueError(f"Algorithm '{policy_spec.algorithm.value}' did not return a callable policy.")
    typed_policy = cast(PolicyCallable, policy)

    session = SimulationSession(cfg=cfg)
    system = session.reset()
    total_reward = 0.0
    last_result = None

    while True:
        actions = typed_policy(system)
        last_result = session.step(actions)
        system = last_result.system
        total_reward += last_result.reward

        if last_result.episode_finished:
            break

    metrics = _summarize_metrics(
        system=system,
        total_reward=total_reward,
        steps_run=last_result.step,
        terminated=last_result.episode_finished and not last_result.time_limit_reached,
        truncated=last_result.time_limit_reached,
        generated_passengers=generated_passengers,
    )

    return EvaluationResultSchema(
        policy=policy_spec,
        metrics=metrics,
        seed=seed,
    )


def _summarize_metrics(
    system: ElevatorSystem,
    total_reward: float,
    steps_run: int,
    terminated: bool,
    truncated: bool,
    generated_passengers: int | None,
) -> EvaluationMetricsSchema:
    delivered = len(system.passengers_at_dest)
    waiting = _count_waiting_passengers(system)
    inside = sum(len(elevator.people_inside_arr) for elevator in system.elevators)
    total_seen = delivered + waiting + inside
    generated = generated_passengers if generated_passengers is not None else total_seen
    completion_rate = delivered / generated if generated else None

    waiting_times = [person.waiting_time for person in system.passengers_at_dest]
    journey_times = [person.journey_time for person in system.passengers_at_dest]
    travel_times = [person.travel_time for person in system.passengers_at_dest]
    journey_times_per_floor = [
        person.journey_time / abs(person.starting_floor - person.desired_floor)
        for person in system.passengers_at_dest
        if abs(person.starting_floor - person.desired_floor) > 0
    ]

    return EvaluationMetricsSchema(
        generated_passengers=generated,
        delivered_passengers=delivered,
        completion_rate=completion_rate,
        passengers_waiting_at_end=waiting,
        passengers_inside_at_end=inside,
        mean_waiting_time=_mean(waiting_times),
        median_waiting_time=_percentile(waiting_times, 50),
        p90_waiting_time=_percentile(waiting_times, 90),
        max_waiting_time=max(waiting_times) if waiting_times else None,
        mean_journey_time=_mean(journey_times),
        median_journey_time=_percentile(journey_times, 50),
        p90_journey_time=_percentile(journey_times, 90),
        mean_travel_time=_mean(travel_times),
        mean_journey_time_per_floor=_mean(journey_times_per_floor),
        total_reward=total_reward,
        steps_run=steps_run,
        terminated=terminated,
        truncated=truncated,
        end_reason=_end_reason(terminated, truncated),
    )


def _count_waiting_passengers(system: ElevatorSystem) -> int:
    return sum(
        1
        for floor in system.people_array
        for person in floor
        if person is not None
    )


def _count_scenario_passengers(scenario_file: str | None, max_steps: int) -> int | None:
    if scenario_file is None:
        return None

    path = Path(scenario_file)
    if not path.is_absolute():
        path = SCENARIO_DIR / scenario_file

    with open(path, "r", newline="") as file:
        reader = csv.DictReader(file)
        return sum(1 for row in reader if int(row["step"]) < max_steps)


def _mean(values: Sequence[float]) -> float | None:
    return float(np.mean(values)) if values else None


def _percentile(values: Sequence[float], percentile: float) -> float | None:
    return float(np.percentile(values, percentile)) if values else None


def _end_reason(terminated: bool, truncated: bool) -> str:
    if truncated:
        return "time_limit"
    if terminated:
        return "terminated"
    return "unknown"


def _format_row(values: Sequence[str], widths: Sequence[int]) -> str:
    return " | ".join(
        str(value).ljust(width)
        for value, width in zip(values, widths, strict=True)
    )


def _format_ratio(value: int | None, total: int | None) -> str:
    if value is None:
        return "-"
    if total is None:
        return str(value)
    return f"{value}/{total}"


def _format_percent(value: float | None) -> str:
    return "-" if value is None else f"{value * 100:.1f}%"


def _format_float(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def _format_value(value) -> str:
    return "-" if value is None else str(value)
