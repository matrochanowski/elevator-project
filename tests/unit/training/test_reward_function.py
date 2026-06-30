import pytest

from simulation.training.rewards import (
    RewardSnapshot,
    RewardTransition,
    reward_function,
)
from simulation.training.schema import RewardMultipliersSchema


REWARD_CONFIG = RewardMultipliersSchema(
    penalty_outside=0.02,
    penalty_inside=0.0,
    reward_pick_up=0.8,
    reward_delivery=1.0,
)


def snapshot(
        requested_floors=None,
        chosen_floors_by_elevator=None,
        people_waiting_by_floor=None,
        people_inside_by_elevator=None,
) -> RewardSnapshot:
    requested_floors = requested_floors or []
    chosen_floors_by_elevator = chosen_floors_by_elevator or [set()]

    if people_waiting_by_floor is None:
        max_floor = max(requested_floors, default=0)
        people_waiting_by_floor = [0] * (max_floor + 1)
        for floor in requested_floors:
            people_waiting_by_floor[floor] = 1

    people_inside_by_elevator = people_inside_by_elevator or [
        0 for _ in chosen_floors_by_elevator
    ]

    return RewardSnapshot(
        requested_floors=frozenset(requested_floors),
        chosen_floors_by_elevator=tuple(
            frozenset(chosen_floors)
            for chosen_floors in chosen_floors_by_elevator
        ),
        elevator_floors=tuple(0 for _ in chosen_floors_by_elevator),
        elevator_states=tuple("STANDING" for _ in chosen_floors_by_elevator),
        elevator_delays=tuple(0 for _ in chosen_floors_by_elevator),
        people_waiting_by_floor=tuple(people_waiting_by_floor),
        people_inside_by_elevator=tuple(people_inside_by_elevator),
        total_people_waiting=sum(people_waiting_by_floor),
        total_people_inside=sum(people_inside_by_elevator),
        passengers_delivered=0,
        total_waiting_time=0,
        total_inside_travel_time=0,
        total_completed_journey_time=0,
    )


def reward(before: RewardSnapshot, after: RewardSnapshot, actions=None) -> float:
    transition = RewardTransition(
        before=before,
        after=after,
        actions=tuple(actions or ["STANDING"]),
        step=0,
    )
    return reward_function(transition, reward_config=REWARD_CONFIG)


class TestZeroReward:
    def test_empty_snapshots_give_zero_reward(self):
        assert reward(snapshot(), snapshot()) == 0.0

    def test_calls_unchanged_give_only_penalty(self):
        result = reward(
            snapshot(requested_floors=[1]),
            snapshot(requested_floors=[1]),
        )

        assert result == pytest.approx(-0.02)


class TestPickupReward:
    def test_single_external_call_cleared(self):
        result = reward(
            snapshot(requested_floors=[2]),
            snapshot(requested_floors=[]),
        )

        assert result == pytest.approx(8.0)

    def test_multiple_external_calls_cleared(self):
        result = reward(
            snapshot(requested_floors=[1, 2, 3]),
            snapshot(requested_floors=[]),
        )

        assert result == pytest.approx(24.0)

    def test_no_reward_for_newly_added_external_call(self):
        result = reward(
            snapshot(requested_floors=[]),
            snapshot(requested_floors=[1]),
        )

        assert result == pytest.approx(-0.02)

    def test_partial_clearance_rewards_only_cleared_floors(self):
        result = reward(
            snapshot(requested_floors=[1, 2]),
            snapshot(requested_floors=[2]),
        )

        assert result == pytest.approx(7.98)


class TestDeliveryReward:
    def test_single_internal_floor_cleared(self):
        result = reward(
            snapshot(chosen_floors_by_elevator=[{3}]),
            snapshot(chosen_floors_by_elevator=[set()]),
        )

        assert result == pytest.approx(10.0)

    def test_multiple_internal_floors_cleared(self):
        result = reward(
            snapshot(chosen_floors_by_elevator=[{1, 3, 5}]),
            snapshot(chosen_floors_by_elevator=[set()]),
        )

        assert result == pytest.approx(30.0)

    def test_no_reward_for_newly_added_chosen_floor(self):
        result = reward(
            snapshot(chosen_floors_by_elevator=[set()]),
            snapshot(chosen_floors_by_elevator=[{2}]),
        )

        assert result == 0.0

    def test_two_elevators_each_deliver_one_floor(self):
        result = reward(
            snapshot(chosen_floors_by_elevator=[{2}, {4}]),
            snapshot(chosen_floors_by_elevator=[set(), set()]),
            actions=["STANDING", "STANDING"],
        )

        assert result == pytest.approx(20.0)


class TestPenalty:
    def test_single_waiting_floor_penalized(self):
        result = reward(
            snapshot(),
            snapshot(requested_floors=[3]),
        )

        assert result == pytest.approx(-0.02)

    def test_multiple_waiting_floors_penalized(self):
        result = reward(
            snapshot(),
            snapshot(requested_floors=[1, 2, 3]),
        )

        assert result == pytest.approx(-0.06)

    def test_penalty_is_based_on_after_snapshot(self):
        result = reward(
            snapshot(requested_floors=[1, 2, 3]),
            snapshot(requested_floors=[3]),
        )

        assert result == pytest.approx(15.98)

    def test_people_inside_penalty_uses_after_snapshot(self):
        reward_config = RewardMultipliersSchema(
            penalty_outside=0.0,
            penalty_inside=0.5,
            reward_pick_up=0.0,
            reward_delivery=0.0,
        )
        transition = RewardTransition(
            before=snapshot(people_inside_by_elevator=[0]),
            after=snapshot(people_inside_by_elevator=[3]),
            actions=("STANDING",),
            step=0,
        )

        result = reward_function(transition, reward_config=reward_config)

        assert result == pytest.approx(-1.5)


class TestCombinedReward:
    def test_pickup_plus_delivery_minus_penalty(self):
        result = reward(
            snapshot(
                requested_floors=[1, 2],
                chosen_floors_by_elevator=[{3}],
            ),
            snapshot(
                requested_floors=[2],
                chosen_floors_by_elevator=[set()],
            ),
        )

        assert result == pytest.approx(17.98)

    def test_all_cleared_no_waiting(self):
        result = reward(
            snapshot(
                requested_floors=[2],
                chosen_floors_by_elevator=[{4}],
            ),
            snapshot(
                requested_floors=[],
                chosen_floors_by_elevator=[set()],
            ),
        )

        assert result == pytest.approx(18.0)
