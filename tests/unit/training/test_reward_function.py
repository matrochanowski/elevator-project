import pytest
from simulation.training.scripts.utils.utils import reward_function
from simulation.training.scripts.utils.schema import ElevatorState, ElevatorSystemState

# Reward multipliers come from FAKE_TRAINING_CONFIG set in conftest.py:
#   reward_pick_up  = 0.8   -> pickup  = n * 10 * 0.8
#   reward_delivery = 1.0   -> delivery = n * 10 * 1.0
#   penalty_outside = 0.02  -> penalty = n * 0.02
#   penalty_inside  = 0.0   -> (disabled)


def elevator_state(current_floor=0, chosen_floors=None, direction=0):
    return ElevatorState(
        current_floor=current_floor,
        chosen_floors=chosen_floors or [],
        direction=direction,
    )


def system_state(elevators=None, external_calls=None):
    if elevators is None:
        elevators = [elevator_state()]
    return ElevatorSystemState(
        elevators=elevators,
        external_calls=external_calls or [],
    )


class TestZeroReward:
    def test_empty_states_give_zero_reward(self):
        reward = reward_function(system_state(), system_state(), ["STANDING"])
        assert reward == 0.0

    def test_calls_unchanged_give_only_penalty(self):
        prev = system_state(external_calls=[1])
        next_ = system_state(external_calls=[1])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(-0.02)


class TestPickupReward:
    def test_single_external_call_cleared(self):
        # 1 * 10 * 0.8 = 8.0
        prev = system_state(external_calls=[2])
        next_ = system_state(external_calls=[])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(8.0)

    def test_multiple_external_calls_cleared(self):
        # 3 * 10 * 0.8 = 24.0
        prev = system_state(external_calls=[1, 2, 3])
        next_ = system_state(external_calls=[])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(24.0)

    def test_no_reward_for_newly_added_external_call(self):
        # cleared = {} -> no pickup reward, only penalty for new call
        prev = system_state(external_calls=[])
        next_ = system_state(external_calls=[1])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(-0.02)

    def test_partial_clearance_rewards_only_cleared_floors(self):
        # cleared = {1}, remaining = {2} -> 8.0 - 0.02 = 7.98
        prev = system_state(external_calls=[1, 2])
        next_ = system_state(external_calls=[2])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(7.98)


class TestDeliveryReward:
    def test_single_internal_floor_cleared(self):
        # 1 * 10 * 1.0 = 10.0
        prev = system_state(elevators=[elevator_state(chosen_floors=[3])])
        next_ = system_state(elevators=[elevator_state(chosen_floors=[])])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(10.0)

    def test_multiple_internal_floors_cleared(self):
        # 3 * 10 * 1.0 = 30.0
        prev = system_state(elevators=[elevator_state(chosen_floors=[1, 3, 5])])
        next_ = system_state(elevators=[elevator_state(chosen_floors=[])])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(30.0)

    def test_no_reward_for_newly_added_chosen_floor(self):
        prev = system_state(elevators=[elevator_state(chosen_floors=[])])
        next_ = system_state(elevators=[elevator_state(chosen_floors=[2])])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == 0.0

    def test_two_elevators_each_deliver_one_floor(self):
        # 2 * 10 * 1.0 = 20.0
        prev = system_state(
            elevators=[
                elevator_state(chosen_floors=[2]),
                elevator_state(chosen_floors=[4]),
            ]
        )
        next_ = system_state(
            elevators=[
                elevator_state(chosen_floors=[]),
                elevator_state(chosen_floors=[]),
            ]
        )
        reward = reward_function(prev, next_, ["STANDING", "STANDING"])
        assert reward == pytest.approx(20.0)


class TestPenalty:
    def test_single_waiting_floor_penalized(self):
        # -1 * 0.02 = -0.02
        prev = system_state()
        next_ = system_state(external_calls=[3])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(-0.02)

    def test_multiple_waiting_floors_penalized(self):
        # -3 * 0.02 = -0.06
        prev = system_state()
        next_ = system_state(external_calls=[1, 2, 3])
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(-0.06)

    def test_penalty_based_on_next_state_not_prev(self):
        # prev has 3 calls, next has 1 -> penalty = -1 * 0.02 (not -3)
        prev = system_state(external_calls=[1, 2, 3])
        next_ = system_state(external_calls=[3])
        reward = reward_function(prev, next_, ["STANDING"])
        # pickup for clearing [1,2]: 2*10*0.8=16.0, penalty for [3]: -0.02
        assert reward == pytest.approx(15.98)


class TestCombinedReward:
    def test_pickup_plus_delivery_minus_penalty(self):
        # pickup: clear [1] -> 8.0
        # delivery: clear [3] -> 10.0
        # penalty: [2] still waiting -> -0.02
        # total: 17.98
        prev = system_state(
            elevators=[elevator_state(chosen_floors=[3])],
            external_calls=[1, 2],
        )
        next_ = system_state(
            elevators=[elevator_state(chosen_floors=[])],
            external_calls=[2],
        )
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(17.98)

    def test_all_cleared_no_waiting(self):
        # pickup + delivery, nothing left waiting
        prev = system_state(
            elevators=[elevator_state(chosen_floors=[4])],
            external_calls=[2],
        )
        next_ = system_state(
            elevators=[elevator_state(chosen_floors=[])],
            external_calls=[],
        )
        reward = reward_function(prev, next_, ["STANDING"])
        assert reward == pytest.approx(18.0)
