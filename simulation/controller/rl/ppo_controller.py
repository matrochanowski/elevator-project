from sb3_contrib import MaskablePPO

from simulation.core.elevator_system import ElevatorSystem
from simulation.engine.actions import decode_actions
from simulation.training.action_masking import get_action_masks
from simulation.training.state_encoding import encode_observation


class PPOController:
    def __init__(self, model_path):
        self.model = MaskablePPO.load(model_path)

    def use_agent(self, elevator_system: ElevatorSystem):
        observation = encode_observation(elevator_system)
        action_masks = get_action_masks(elevator_system)
        action, _states = self.model.predict(
            observation,
            action_masks=action_masks,
            deterministic=True,
        )
        return decode_actions(
            action,
            n_elevators=len(elevator_system.elevators),
        )
