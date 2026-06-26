import pytest
from simulation.core.elevator import Elevator
from simulation.core.elevator_system import ElevatorSystem
from simulation.training.scripts.utils.utils import decode_state, get_state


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


class TestGetState:
    def test_current_floor_reflected(self):
        system = build_system()
        system.elevators[0].current_floor = 3
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].current_floor == 3

    def test_standing_direction_is_zero(self):
        system = build_system()
        system.elevators[0].state = "STANDING"
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].direction == 0

    def test_up_direction_is_positive(self):
        system = build_system()
        system.elevators[0].state = "UP"
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].direction == 1

    def test_down_direction_is_negative(self):
        system = build_system()
        system.elevators[0].state = "DOWN"
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].direction == -1

    def test_chosen_floors_reflected(self):
        system = build_system()
        system.elevators[0].chosen_floors = [1, 3]
        decoded = decode_state(get_state(system), system)
        assert set(decoded.elevators[0].chosen_floors) == {1, 3}

    def test_external_calls_reflected(self):
        system = build_system()
        system.requested_floors = [0, 2, 4]
        decoded = decode_state(get_state(system), system)
        assert set(decoded.external_calls) == {0, 2, 4}

    def test_empty_system_has_zero_state(self):
        system = build_system()
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].current_floor == 0
        assert decoded.elevators[0].direction == 0
        assert decoded.elevators[0].chosen_floors == []
        assert decoded.external_calls == []

    def test_state_length_matches_expected_formula(self):
        n_elevators = 2
        max_floor = 5
        n_floors = max_floor + 1
        system = build_system(max_floor=max_floor, n_elevators=n_elevators)
        state = get_state(system)
        # Each elevator: n_floors (position) + n_floors (chosen) + 1 (direction)
        # Global: n_floors (external calls)
        expected_len = n_elevators * (n_floors + n_floors + 1) + n_floors
        assert len(state) == expected_len


class TestDecodeState:
    def test_roundtrip_current_floor(self):
        system = build_system()
        system.elevators[0].current_floor = 4
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].current_floor == 4

    def test_roundtrip_two_elevators_floors(self):
        system = build_system(n_elevators=2)
        system.elevators[0].current_floor = 1
        system.elevators[1].current_floor = 4
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].current_floor == 1
        assert decoded.elevators[1].current_floor == 4

    def test_roundtrip_two_elevators_directions(self):
        system = build_system(n_elevators=2)
        system.elevators[0].state = "UP"
        system.elevators[1].state = "DOWN"
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].direction == 1
        assert decoded.elevators[1].direction == -1

    def test_roundtrip_multiple_chosen_floors(self):
        system = build_system()
        system.elevators[0].chosen_floors = [1, 3, 5]
        decoded = decode_state(get_state(system), system)
        assert set(decoded.elevators[0].chosen_floors) == {1, 3, 5}

    def test_roundtrip_external_calls(self):
        system = build_system()
        system.requested_floors = [2, 4]
        decoded = decode_state(get_state(system), system)
        assert set(decoded.external_calls) == {2, 4}

    def test_roundtrip_floor_zero_encoded_correctly(self):
        system = build_system()
        system.elevators[0].current_floor = 0
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].current_floor == 0

    def test_roundtrip_max_floor_encoded_correctly(self):
        max_floor = 5
        system = build_system(max_floor=max_floor, starting_floor=max_floor)
        decoded = decode_state(get_state(system), system)
        assert decoded.elevators[0].current_floor == max_floor
