import numpy as np

from simulation.core.elevator_system import ElevatorSystem


DIRECTION_TO_FLOAT = {
    "DOWN": -1.0,
    "STANDING": 0.0,
    "UP": 1.0,
}


def get_observation_size(n_elevators: int, n_floors: int) -> int:
    return n_elevators * (1 + n_floors + 1) + n_floors


def encode_observation(system: ElevatorSystem) -> np.ndarray:
    n_floors = system.max_floor + 1
    max_floor = max(system.max_floor, 1)
    values: list[float] = []

    for elevator in system.elevators:
        values.append(elevator.current_floor / max_floor)

        chosen_floors = np.zeros(n_floors, dtype=np.float32)
        for floor in elevator.chosen_floors:
            if 0 <= floor < n_floors:
                chosen_floors[floor] = 1.0
        values.extend(chosen_floors.tolist())

        values.append(DIRECTION_TO_FLOAT.get(elevator.state, 0.0))

    external_calls = np.zeros(n_floors, dtype=np.float32)
    for floor in system.requested_floors:
        if 0 <= floor < n_floors:
            external_calls[floor] = 1.0
    values.extend(external_calls.tolist())

    return np.asarray(values, dtype=np.float32)


def encode_tabular_state(system: ElevatorSystem) -> tuple[int, ...]:
    state = []

    for elevator in system.elevators:
        floors = np.zeros(system.max_floor + 1, dtype=int)
        floors[elevator.current_floor] = 1
        state.extend(floors.tolist())

        chosen = np.zeros(system.max_floor + 1, dtype=int)
        for floor in elevator.chosen_floors:
            if 0 <= floor <= system.max_floor:
                chosen[floor] = 1
        state.extend(chosen.tolist())

        if elevator.state == "UP":
            direction = 1
        elif elevator.state == "DOWN":
            direction = -1
        else:
            direction = 0
        state.append(direction)

    external_calls = np.zeros(system.max_floor + 1, dtype=int)
    for floor in system.requested_floors:
        if 0 <= floor <= system.max_floor:
            external_calls[floor] = 1
    state.extend(external_calls.tolist())

    return tuple(state)


get_state = encode_tabular_state
