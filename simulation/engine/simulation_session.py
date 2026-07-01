from dataclasses import dataclass, field
from typing import Any, Callable

from simulation import config
from simulation.core.elevator_system import ElevatorSystem
from simulation.engine.actions import VALID_ACTIONS
from simulation.engine.step_operator import operator
from simulation.engine.system_factory import build_elevator_system
from simulation.engine.traffic_generator import TrafficGeneratorProtocol, TrafficGenerator
from simulation.schema import ConfigSchema, TrafficConfigSchema
from simulation.training.rewards import (
    RewardTransition,
    collect_reward_snapshot,
    reward_function,
)
from simulation.training.schema import RewardMultipliersSchema


@dataclass
class SimulationStepResult:
    system: ElevatorSystem
    reward: float
    step: int
    time_limit_reached: bool
    episode_finished: bool
    metrics: dict[str, Any] = field(default_factory=dict)


class SimulationSession:
    def __init__(self,
                 cfg: ConfigSchema | dict | None = None,
                 reward_config: RewardMultipliersSchema | dict | None = None,
                 include_reward_snapshots_in_metrics: bool = False,
                 traffic_generator_factory: Callable[[TrafficConfigSchema], TrafficGeneratorProtocol] | None = None):
        if cfg is None:
            self.cfg = config.load_config()
        elif isinstance(cfg, ConfigSchema):
            self.cfg = cfg
        else:
            self.cfg = ConfigSchema.model_validate(cfg)

        if reward_config is None:
            self.reward_config = None
        elif isinstance(reward_config, RewardMultipliersSchema):
            self.reward_config = reward_config
        else:
            self.reward_config = RewardMultipliersSchema.model_validate(reward_config)

        self.current_step = 0
        self.system: ElevatorSystem | None = None
        self.traffic_generator: TrafficGeneratorProtocol | None = None
        self.include_reward_snapshots_in_metrics = include_reward_snapshots_in_metrics
        self.traffic_generator_factory = traffic_generator_factory or TrafficGenerator

    def reset(self) -> ElevatorSystem:
        self.current_step = 0
        self.system = self._build_system()
        self.traffic_generator = self.traffic_generator_factory(traffic_config=self.cfg.traffic)
        return self.system

    def step(self, actions: list[str]) -> SimulationStepResult:
        if self.system is None or self.traffic_generator is None:
            self.reset()

        self._validate_actions(actions)

        before_snapshot = collect_reward_snapshot(self.system)

        self.system = operator(
            actions=actions,
            elevator_system=self.system,
            step=self.current_step,
            traffic_generator=self.traffic_generator,
        )

        after_snapshot = collect_reward_snapshot(self.system)
        transition = RewardTransition(
            before=before_snapshot,
            after=after_snapshot,
            actions=tuple(actions),
            step=self.current_step,
        )

        reward = reward_function(
            transition,
            reward_config=self.reward_config,
        )

        self.current_step += 1

        time_limit_reached = self.current_step >= self.cfg.steps
        episode_finished = self._is_episode_finished(time_limit_reached)

        return SimulationStepResult(
            system=self.system,
            reward=reward,
            step=self.current_step,
            time_limit_reached=time_limit_reached,
            episode_finished=episode_finished,
            metrics=self._collect_metrics(transition),
        )

    def _build_system(self) -> ElevatorSystem:
        return build_elevator_system(self.cfg)

    def _validate_actions(self, actions: list[str]) -> None:
        if self.system is None:
            raise RuntimeError("SimulationSession must be reset before validating actions.")

        if len(actions) != len(self.system.elevators):
            raise ValueError(
                f"Expected {len(self.system.elevators)} actions, got {len(actions)}."
            )

        invalid_actions = [action for action in actions if action not in VALID_ACTIONS]

        if invalid_actions:
            raise ValueError(f"Invalid elevator actions: {invalid_actions}.")

    def _is_episode_finished(self, time_limit_reached: bool) -> bool:
        if time_limit_reached:
            return True

        total_waiting = sum(
            1
            for floor in self.system.people_array
            for person in floor
            if person is not None
        )

        total_capacity = sum(
            elevator.max_people_inside
            for elevator in self.system.elevators
        )

        return total_waiting > total_capacity

    def _collect_metrics(self, transition: RewardTransition) -> dict[str, Any]:
        metrics = {
            "actions": list(transition.actions),
            "current_step": self.current_step,
            "people_waiting": transition.after.total_people_waiting,
            "people_inside": transition.after.total_people_inside,
            "passengers_delivered": transition.after.passengers_delivered,
            "requested_floors": list(transition.after.requested_floors),
        }

        if self.include_reward_snapshots_in_metrics:
            metrics["reward_before"] = transition.before.as_metrics()
            metrics["reward_after"] = transition.after.as_metrics()

        return metrics
