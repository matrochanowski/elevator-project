from simulation.core.elevator import Elevator
from simulation.core.elevator_system import ElevatorSystem
from simulation.core.person import Person
from simulation.engine.step_operator import operator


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


class StubTrafficGenerator:
    def __init__(self, generated_floors=None):
        self.generated_floors = generated_floors or []
        self.calls = []

    def generate(self, elevator_system, step):
        self.calls.append((elevator_system, step))
        return self.generated_floors


def run_operator(actions, system, step=0, generated_floors=None):
    traffic_generator = StubTrafficGenerator(generated_floors)
    result = operator(actions, system, step, traffic_generator)
    return result, traffic_generator


class TestElevatorMovement:
    def test_up_increments_floor(self):
        system = build_system(starting_floor=2)
        run_operator(["UP"], system)
        assert system.elevators[0].current_floor == 3

    def test_down_decrements_floor(self):
        system = build_system(starting_floor=2)
        run_operator(["DOWN"], system)
        assert system.elevators[0].current_floor == 1

    def test_standing_does_not_move(self):
        system = build_system(starting_floor=2)
        run_operator(["STANDING"], system)
        assert system.elevators[0].current_floor == 2

    def test_up_at_max_floor_does_not_exceed(self):
        system = build_system(max_floor=5, starting_floor=5)
        run_operator(["UP"], system)
        assert system.elevators[0].current_floor == 5

    def test_down_at_floor_zero_does_not_go_below(self):
        system = build_system(starting_floor=0)
        run_operator(["DOWN"], system)
        assert system.elevators[0].current_floor == 0

    def test_up_sets_state_to_up(self):
        system = build_system(starting_floor=1)
        run_operator(["UP"], system)
        assert system.elevators[0].state == "UP"

    def test_down_sets_state_to_down(self):
        system = build_system(starting_floor=3)
        run_operator(["DOWN"], system)
        assert system.elevators[0].state == "DOWN"

    def test_standing_sets_state_to_standing(self):
        system = build_system(starting_floor=2)
        run_operator(["STANDING"], system)
        assert system.elevators[0].state == "STANDING"

    def test_two_elevators_independent_actions(self):
        system = build_system(n_elevators=2, starting_floor=2)
        run_operator(["UP", "DOWN"], system)
        assert system.elevators[0].current_floor == 3
        assert system.elevators[1].current_floor == 1


class TestElevatorDelay:
    def test_delay_blocks_movement(self):
        system = build_system(starting_floor=2)
        system.elevators[0].delay = 5
        run_operator(["UP"], system)
        assert system.elevators[0].current_floor == 2

    def test_delay_is_decremented_each_step(self):
        system = build_system(starting_floor=2)
        system.elevators[0].delay = 3
        run_operator(["UP"], system)
        assert system.elevators[0].delay == 2

    def test_movement_increases_delay(self):
        system = build_system(starting_floor=2)
        assert system.elevators[0].delay == 0
        run_operator(["UP"], system)
        assert system.elevators[0].delay > 0


class TestWaitingTimeUpdate:
    def test_floor_passenger_waiting_time_incremented(self):
        system = build_system()
        person = Person(step=0, starting_floor=1, desired_floor=3)
        system.people_array[1, 0] = person
        initial_time = person.journey_time
        run_operator(["STANDING"], system)
        assert person.journey_time == initial_time + 1

    def test_elevator_passenger_travel_time_incremented(self):
        system = build_system(starting_floor=2)
        person = Person(step=0, starting_floor=0, desired_floor=5)
        person.enter_elevator()
        system.elevators[0].people_inside_arr.append(person)
        system.elevators[0].add_floor_to_chosen_queue(5)
        initial_time = person.journey_time
        run_operator(["UP"], system)
        assert person.journey_time == initial_time + 1

    def test_empty_system_no_waiting_time_errors(self):
        system = build_system()
        run_operator(["STANDING"], system)  # must not raise


class TestPassengerBoarding:
    def test_passenger_boards_at_requested_floor(self):
        system = build_system(starting_floor=2)
        person = Person(step=0, starting_floor=2, desired_floor=4)
        system.people_array[2, 0] = person
        system.add_floor_to_requested_queue(2)
        run_operator(["STANDING"], system)
        assert system.elevators[0].people_inside_int == 1

    def test_boarded_floor_removed_from_requested(self):
        system = build_system(starting_floor=2)
        person = Person(step=0, starting_floor=2, desired_floor=4)
        system.people_array[2, 0] = person
        system.add_floor_to_requested_queue(2)
        run_operator(["STANDING"], system)
        assert 2 not in system.requested_floors

    def test_elevator_does_not_board_when_moving(self):
        system = build_system(starting_floor=2)
        person = Person(step=0, starting_floor=2, desired_floor=4)
        system.people_array[2, 0] = person
        system.add_floor_to_requested_queue(2)
        run_operator(["UP"], system)
        assert system.elevators[0].people_inside_int == 0

    def test_passenger_alights_at_destination(self):
        system = build_system(starting_floor=3)
        person = Person(step=0, starting_floor=0, desired_floor=3)
        person.enter_elevator()
        system.elevators[0].people_inside_arr.append(person)
        system.elevators[0].update_people_inside()
        run_operator(["STANDING"], system)
        assert system.elevators[0].people_inside_int == 0
        assert person in system.passengers_at_dest

    def test_boarding_adds_delay(self):
        system = build_system(starting_floor=1)
        person = Person(step=0, starting_floor=1, desired_floor=4)
        system.people_array[1, 0] = person
        system.add_floor_to_requested_queue(1)
        run_operator(["STANDING"], system)
        assert system.elevators[0].delay > 0


class TestTrafficGenerationIntegration:
    def test_operator_calls_traffic_generator_with_system_and_step(self):
        system = build_system()
        _, traffic_generator = run_operator(["STANDING"], system, step=7)

        assert traffic_generator.calls == [(system, 7)]

    def test_generated_floors_are_added_to_requested_queue(self):
        system = build_system()
        run_operator(["STANDING"], system, generated_floors=[3, 1])

        assert system.requested_floors == [3, 1]

    def test_already_requested_generated_floor_is_not_duplicated(self):
        system = build_system()
        system.add_floor_to_requested_queue(3)
        run_operator(["STANDING"], system, generated_floors=[3, 1])

        assert system.requested_floors == [3, 1]
