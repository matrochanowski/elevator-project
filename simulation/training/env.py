import random
from typing import Any

import numpy as np

import gymnasium as gym
from gymnasium import spaces

from simulation.engine.actions import decode_actions
from simulation.engine.simulation_session import SimulationSession
from simulation.schema import ConfigSchema
from simulation.training.action_masking import get_action_masks
from simulation.training.schema import RewardMultipliersSchema
from simulation.training.state_encoding import encode_observation, get_observation_size


class ElevatorGymEnv(gym.Env):
    metadata = {
        "render_modes": ["human", "ansi"],
        "render_fps": 15,
    }

    def __init__(
        self,
        cfg: ConfigSchema | dict,
        reward_config: RewardMultipliersSchema | dict | None = None,
        render_mode: str | None = None,
        include_reward_snapshots_in_info: bool = False,
        traffic_generator_factory=None,
    ):
        super().__init__()

        self.cfg = cfg if isinstance(cfg, ConfigSchema) else ConfigSchema.model_validate(cfg)
        self.reward_config = reward_config
        self.render_mode = render_mode
        self.include_reward_snapshots_in_info = include_reward_snapshots_in_info
        self.traffic_generator_factory = traffic_generator_factory

        self.n_elevators = len(self.cfg.elevators)
        self.n_floors = self.cfg.floors + 1

        if self.n_elevators == 1:
            self.action_space = spaces.Discrete(3)
        else:
            self.action_space = spaces.MultiDiscrete([3] * self.n_elevators)

        obs_size = get_observation_size(
            n_elevators=self.n_elevators,
            n_floors=self.n_floors,
        )

        self.observation_space = spaces.Box(
            low=-1.0,
            high=1.0,
            shape=(obs_size,),
            dtype=np.float32,
        )

        self.session: SimulationSession | None = None
        self.system = None

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ):
        super().reset(seed=seed)

        cfg = self.cfg
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)

            traffic = self.cfg.traffic.model_copy(update={"seed": seed})
            cfg = self.cfg.model_copy(update={"traffic": traffic})

        self.session = SimulationSession(
            cfg=cfg,
            reward_config=self.reward_config,
            include_reward_snapshots_in_metrics=self.include_reward_snapshots_in_info,
            traffic_generator_factory=self.traffic_generator_factory,
        )

        self.system = self.session.reset()
        observation = encode_observation(self.system)

        info = self._make_info()
        return observation, info

    def step(self, action):
        if self.session is None or self.system is None:
            self.reset()

        actions = decode_actions(action, n_elevators=self.n_elevators)

        result = self.session.step(actions)
        self.system = result.system

        observation = encode_observation(self.system)
        reward = float(result.reward)

        terminated = bool(result.episode_finished and not result.time_limit_reached)
        if terminated:
            reward -= 500
        truncated = bool(result.time_limit_reached)

        info = self._make_info(result.metrics)
        return observation, reward, terminated, truncated, info

    def render(self):
        if self.system is None:
            return None

        text = str(self.system)

        if self.render_mode == "ansi":
            return text

        if self.render_mode == "human":
            print(text)
            return None

        return None

    def close(self):
        self.session = None
        self.system = None

    def _make_info(self, metrics: dict[str, Any] | None = None) -> dict[str, Any]:
        info = {
            "step": self.session.current_step if self.session else 0,
        }

        if metrics:
            info.update(metrics)

        return info

    def action_masks(self) -> np.ndarray:
        return get_action_masks(self.system)
