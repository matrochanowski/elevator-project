import numpy as np

from simulation.controller.rl import ppo_controller
from simulation.controller.rl.ppo_controller import PPOController
from simulation.engine.actions import ACTION_NAME_TO_INDEX


class FakeModel:
    def __init__(self):
        self.observation = None
        self.action_masks = None
        self.deterministic = None

    def predict(self, observation, action_masks=None, deterministic=False):
        self.observation = observation
        self.action_masks = action_masks
        self.deterministic = deterministic
        return np.array([ACTION_NAME_TO_INDEX["UP"], ACTION_NAME_TO_INDEX["DOWN"]]), None


class FakeMaskablePPO:
    loaded_path = None
    model = FakeModel()

    @classmethod
    def load(cls, model_path):
        cls.loaded_path = model_path
        return cls.model


def test_ppo_controller_loads_model_and_decodes_actions(monkeypatch, system_two_elevators):
    monkeypatch.setattr(ppo_controller, "MaskablePPO", FakeMaskablePPO)
    system_two_elevators.elevators[0].current_floor = 2
    system_two_elevators.elevators[1].current_floor = 2

    controller = PPOController("model.zip")

    assert FakeMaskablePPO.loaded_path == "model.zip"
    assert controller.use_agent(system_two_elevators) == ["UP", "DOWN"]
    assert FakeMaskablePPO.model.deterministic is True
    assert FakeMaskablePPO.model.observation.shape == (22,)
    np.testing.assert_array_equal(
        FakeMaskablePPO.model.action_masks,
        np.array([True, True, True, True, True, True], dtype=bool),
    )
