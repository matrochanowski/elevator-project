import numpy as np

from simulation.core.elevator_system import ElevatorSystem
from simulation.engine.actions import ACTION_NAME_TO_INDEX


def get_action_masks(system: ElevatorSystem) -> np.ndarray:
    masks = []

    for elevator in system.elevators:
        elevator_mask = [True, True, True]

        if elevator.current_floor <= 0:
            elevator_mask[ACTION_NAME_TO_INDEX["DOWN"]] = False

        if elevator.current_floor >= elevator.max_possible_floor:
            elevator_mask[ACTION_NAME_TO_INDEX["UP"]] = False

        if elevator.delay > 0 and elevator.state in ("UP", "DOWN"):
            current_state_index = ACTION_NAME_TO_INDEX[elevator.state]
            if elevator_mask[current_state_index]:
                elevator_mask = [False, False, False]
                elevator_mask[current_state_index] = True

        masks.extend(elevator_mask)

    return np.array(masks, dtype=bool)
