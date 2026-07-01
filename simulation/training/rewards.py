from dataclasses import dataclass, field
from typing import Any

from simulation.core.elevator_system import ElevatorSystem
from simulation.training.config import load_training_config
from simulation.training.schema import RewardMultipliersSchema


DEFAULT_REWARD_CONFIG = load_training_config().reward_params


@dataclass(frozen=True)
class RewardSnapshot:
    requested_floors: frozenset[int]
    chosen_floors_by_elevator: tuple[frozenset[int], ...]
    elevator_floors: tuple[int, ...]
    elevator_states: tuple[str, ...]
    elevator_delays: tuple[int, ...]
    people_waiting_by_floor: tuple[int, ...]
    people_inside_by_elevator: tuple[int, ...]
    total_people_waiting: int
    total_people_inside: int
    passengers_delivered: int
    total_waiting_time: int
    total_inside_travel_time: int
    total_completed_journey_time: int
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def waiting_floor_count(self) -> int:
        return sum(count > 0 for count in self.people_waiting_by_floor)

    def as_metrics(self) -> dict[str, Any]:
        return {
            "requested_floors": list(self.requested_floors),
            "chosen_floors_by_elevator": [
                list(chosen_floors)
                for chosen_floors in self.chosen_floors_by_elevator
            ],
            "elevator_floors": list(self.elevator_floors),
            "elevator_states": list(self.elevator_states),
            "elevator_delays": list(self.elevator_delays),
            "people_waiting_by_floor": list(self.people_waiting_by_floor),
            "people_inside_by_elevator": list(self.people_inside_by_elevator),
            "total_people_waiting": self.total_people_waiting,
            "total_people_inside": self.total_people_inside,
            "passengers_delivered": self.passengers_delivered,
            "total_waiting_time": self.total_waiting_time,
            "total_inside_travel_time": self.total_inside_travel_time,
            "total_completed_journey_time": self.total_completed_journey_time,
            **self.extra,
        }


@dataclass(frozen=True)
class RewardTransition:
    before: RewardSnapshot
    after: RewardSnapshot
    actions: tuple[str, ...]
    step: int


def collect_reward_snapshot(system: ElevatorSystem) -> RewardSnapshot:
    people_waiting_by_floor = []
    total_waiting_time = 0

    for floor in system.people_array:
        people_on_floor = [person for person in floor if person is not None]
        people_waiting_by_floor.append(len(people_on_floor))
        total_waiting_time += sum(person.waiting_time for person in people_on_floor)

    people_inside_by_elevator = []
    total_inside_travel_time = 0

    for elevator in system.elevators:
        people_inside_by_elevator.append(len(elevator.people_inside_arr))
        total_inside_travel_time += sum(
            person.travel_time
            for person in elevator.people_inside_arr
        )

    total_completed_journey_time = sum(
        person.journey_time
        for person in system.passengers_at_dest
    )

    return RewardSnapshot(
        requested_floors=frozenset(system.requested_floors),
        chosen_floors_by_elevator=tuple(
            frozenset(elevator.chosen_floors)
            for elevator in system.elevators
        ),
        elevator_floors=tuple(elevator.current_floor for elevator in system.elevators),
        elevator_states=tuple(elevator.state for elevator in system.elevators),
        elevator_delays=tuple(elevator.delay for elevator in system.elevators),
        people_waiting_by_floor=tuple(people_waiting_by_floor),
        people_inside_by_elevator=tuple(people_inside_by_elevator),
        total_people_waiting=sum(people_waiting_by_floor),
        total_people_inside=sum(people_inside_by_elevator),
        passengers_delivered=len(system.passengers_at_dest),
        total_waiting_time=total_waiting_time,
        total_inside_travel_time=total_inside_travel_time,
        total_completed_journey_time=total_completed_journey_time,
    )


def reward_function(
    transition: RewardTransition,
    reward_config: RewardMultipliersSchema | None = None,
) -> float:
    reward_params = reward_config or DEFAULT_REWARD_CONFIG
    reward = 0.0

    removed_external = transition.before.requested_floors - transition.after.requested_floors
    reward += len(removed_external) * 10 * reward_params.reward_pick_up

    for before_chosen, after_chosen in zip(
        transition.before.chosen_floors_by_elevator,
        transition.after.chosen_floors_by_elevator,
    ):
        reward += len(before_chosen - after_chosen) * 10 * reward_params.reward_delivery

    reward -= transition.after.waiting_floor_count * reward_params.penalty_outside
    reward -= transition.after.total_people_inside * reward_params.penalty_inside

    # --- KARA ZA ZMIANĘ KIERUNKU (COMMITMENT PENALTY) ---
    for i, (state_before, state_after) in enumerate(
            zip(transition.before.elevator_states, transition.after.elevator_states)):
        floor_before = transition.before.elevator_floors[i]

        # Interesuje nas sytuacja, gdy winda jechała w górę, a nagle zmieniła kierunek (lub odwrotnie)
        if state_before == "UP" and state_after == "DOWN":
            # Sprawdzamy, czy nad windą były jeszcze jakieś żądania (wewnętrzne lub zewnętrzne)
            has_requests_above = (
                    any(f > floor_before for f in transition.before.chosen_floors_by_elevator[i]) or
                    any(f > floor_before for f in transition.before.requested_floors)
            )
            if has_requests_above:
                reward -= 15.0

        elif state_before == "DOWN" and state_after == "UP":
            # Sprawdzamy, czy pod windą były jeszcze jakieś żądania
            has_requests_below = (
                    any(f < floor_before for f in transition.before.chosen_floors_by_elevator[i]) or
                    any(f < floor_before for f in transition.before.requested_floors)
            )
            if has_requests_below:
                reward -= 15.0

    return reward
