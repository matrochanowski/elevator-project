from simulation.core.person import Person
from simulation.training.rewards import collect_reward_snapshot
from tests.conftest import build_system


def test_collect_reward_snapshot_counts_waiting_people_by_floor():
    system = build_system(max_floor=3, max_people_floor=4)
    system.people_array[1, 0] = Person(step=0, starting_floor=1, desired_floor=3)
    system.people_array[1, 1] = Person(step=0, starting_floor=1, desired_floor=2)
    system.people_array[2, 0] = Person(step=0, starting_floor=2, desired_floor=0)

    snapshot = collect_reward_snapshot(system)

    assert snapshot.people_waiting_by_floor == (0, 2, 1, 0)
    assert snapshot.total_people_waiting == 3
    assert snapshot.waiting_floor_count == 2


def test_collect_reward_snapshot_sums_waiting_and_travel_times():
    system = build_system(max_floor=3, max_people_floor=4)
    waiting_person = Person(step=0, starting_floor=1, desired_floor=3)
    waiting_person.waiting_time = 5
    system.people_array[1, 0] = waiting_person

    inside_person = Person(step=0, starting_floor=0, desired_floor=2)
    inside_person.enter_elevator()
    inside_person.travel_time = 7
    system.elevators[0].people_inside_arr.append(inside_person)

    completed_person = Person(step=0, starting_floor=0, desired_floor=1)
    completed_person.journey_time = 11
    completed_person.leave_elevator()
    system.passengers_at_dest.append(completed_person)

    snapshot = collect_reward_snapshot(system)

    assert snapshot.total_waiting_time == 5
    assert snapshot.total_inside_travel_time == 7
    assert snapshot.total_completed_journey_time == 11
    assert snapshot.total_people_inside == 1
    assert snapshot.passengers_delivered == 1


def test_collect_reward_snapshot_records_elevator_state():
    system = build_system(max_floor=3, n_elevators=2)
    system.elevators[0].current_floor = 1
    system.elevators[0].state = "UP"
    system.elevators[0].delay = 4
    system.elevators[0].chosen_floors = [3]
    system.elevators[1].current_floor = 2
    system.elevators[1].state = "DOWN"
    system.requested_floors = [1, 2]

    snapshot = collect_reward_snapshot(system)

    assert snapshot.requested_floors == frozenset({1, 2})
    assert snapshot.chosen_floors_by_elevator == (frozenset({3}), frozenset())
    assert snapshot.elevator_floors == (1, 2)
    assert snapshot.elevator_states == ("UP", "DOWN")
    assert snapshot.elevator_delays == (4, 0)
