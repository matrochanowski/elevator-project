import numpy as np

from simulation.core.elevator import Elevator
from simulation.core.elevator_system import ElevatorSystem
from simulation.training.state_encoding import (
    encode_observation,
    encode_tabular_state,
    get_observation_size,
    get_state,
)


def build_system(max_floor=5, max_people_floor=10, n_elevators=1, starting_floor=0):
    system = ElevatorSystem(max_floor=max_floor, max_people_per_floor=max_people_floor)
    system.elevators = [
        Elevator(
            max_people_inside=4,
            max_possible_floor=max_floor,
            starting_floor=starting_floor,
        )
        for _ in range(n_elevators)
    ]
    return system


def tabular_parts(state, n_elevators, n_floors):
    elevators = []
    idx = 0

    for _ in range(n_elevators):
        position = state[idx: idx + n_floors]
        idx += n_floors
        chosen = state[idx: idx + n_floors]
        idx += n_floors
        direction = state[idx]
        idx += 1
        elevators.append((position, chosen, direction))

    external_calls = state[idx: idx + n_floors]
    return elevators, external_calls


class TestTabularState:
    def test_current_floor_reflected(self):
        system = build_system()
        system.elevators[0].current_floor = 3

        elevators, _ = tabular_parts(
            encode_tabular_state(system),
            n_elevators=1,
            n_floors=system.max_floor + 1,
        )

        assert elevators[0][0][3] == 1

    def test_standing_direction_is_zero(self):
        system = build_system()
        system.elevators[0].state = "STANDING"

        elevators, _ = tabular_parts(get_state(system), 1, system.max_floor + 1)

        assert elevators[0][2] == 0

    def test_up_direction_is_positive(self):
        system = build_system()
        system.elevators[0].state = "UP"

        elevators, _ = tabular_parts(get_state(system), 1, system.max_floor + 1)

        assert elevators[0][2] == 1

    def test_down_direction_is_negative(self):
        system = build_system()
        system.elevators[0].state = "DOWN"

        elevators, _ = tabular_parts(get_state(system), 1, system.max_floor + 1)

        assert elevators[0][2] == -1

    def test_chosen_floors_reflected(self):
        system = build_system()
        system.elevators[0].chosen_floors = [1, 3]

        elevators, _ = tabular_parts(get_state(system), 1, system.max_floor + 1)

        assert elevators[0][1][1] == 1
        assert elevators[0][1][3] == 1

    def test_external_calls_reflected(self):
        system = build_system()
        system.requested_floors = [0, 2, 4]

        _, external_calls = tabular_parts(get_state(system), 1, system.max_floor + 1)

        assert external_calls[0] == 1
        assert external_calls[2] == 1
        assert external_calls[4] == 1

    def test_empty_system_has_zero_state_except_starting_floor(self):
        system = build_system()

        elevators, external_calls = tabular_parts(get_state(system), 1, system.max_floor + 1)

        assert elevators[0][0][0] == 1
        assert sum(elevators[0][1]) == 0
        assert elevators[0][2] == 0
        assert sum(external_calls) == 0

    def test_state_length_matches_expected_formula(self):
        n_elevators = 2
        max_floor = 5
        n_floors = max_floor + 1
        system = build_system(max_floor=max_floor, n_elevators=n_elevators)

        state = get_state(system)

        expected_len = n_elevators * (n_floors + n_floors + 1) + n_floors
        assert len(state) == expected_len


class TestObservationEncoding:
    def test_returns_float32_numpy_array(self):
        system = build_system()

        observation = encode_observation(system)

        assert isinstance(observation, np.ndarray)
        assert observation.dtype == np.float32

    def test_observation_length_matches_expected_formula(self):
        system = build_system(max_floor=5, n_elevators=2)
        n_floors = system.max_floor + 1

        observation = encode_observation(system)

        assert len(observation) == get_observation_size(2, n_floors)

    def test_current_floor_is_normalized(self):
        system = build_system(max_floor=5)
        system.elevators[0].current_floor = 3

        observation = encode_observation(system)

        assert observation[0] == np.float32(3 / 5)

    def test_chosen_floors_are_binary_encoded(self):
        system = build_system(max_floor=5)
        system.elevators[0].chosen_floors = [1, 3]

        observation = encode_observation(system)

        assert observation[1 + 1] == 1.0
        assert observation[1 + 3] == 1.0

    def test_direction_is_encoded(self):
        system = build_system()
        system.elevators[0].state = "DOWN"

        observation = encode_observation(system)

        direction_idx = 1 + (system.max_floor + 1)
        assert observation[direction_idx] == -1.0

    def test_external_calls_are_binary_encoded(self):
        system = build_system(max_floor=5)
        system.requested_floors = [2, 4]

        observation = encode_observation(system)

        external_start = 1 + (system.max_floor + 1) + 1
        assert observation[external_start + 2] == 1.0
        assert observation[external_start + 4] == 1.0

    def test_multi_elevator_offsets_do_not_overlap(self):
        system = build_system(max_floor=3, n_elevators=2)
        n_floors = system.max_floor + 1
        per_elevator_size = 1 + n_floors + 1
        system.elevators[0].current_floor = 1
        system.elevators[0].chosen_floors = [3]
        system.elevators[0].state = "UP"
        system.elevators[1].current_floor = 2
        system.elevators[1].chosen_floors = [1]
        system.elevators[1].state = "DOWN"

        observation = encode_observation(system)

        first_start = 0
        second_start = per_elevator_size
        assert observation[first_start] == np.float32(1 / 3)
        assert observation[first_start + 1 + 3] == 1.0
        assert observation[first_start + 1 + n_floors] == 1.0
        assert observation[second_start] == np.float32(2 / 3)
        assert observation[second_start + 1 + 1] == 1.0
        assert observation[second_start + 1 + n_floors] == -1.0
