import numpy as np

from simulation.engine.actions import ACTION_NAME_TO_INDEX
from simulation.enums import TrafficGeneratorEnum, UpPeakParams
from simulation.schema import ConfigSchema, ElevatorConfigSchema, TrafficConfigSchema
from simulation.training.env import ElevatorGymEnv


def make_env(n_elevators=2):
    cfg = ConfigSchema(
        floors=5,
        max_people_floor=10,
        steps=10,
        visualisation=False,
        elevators=[
            ElevatorConfigSchema(max_people=5, speed=5, starting_floor=0)
            for _ in range(n_elevators)
        ],
        algorithm=None,
        traffic=TrafficConfigSchema(
            generator_type=TrafficGeneratorEnum.UP_PEAK,
            intensity=0.0,
            seed=None,
            up_peak_params=UpPeakParams(arrival_floor=0),
        ),
    )
    env = ElevatorGymEnv(cfg=cfg)
    env.reset()
    return env


def action_mask_for(action_name: str) -> list[bool]:
    mask = [False, False, False]
    mask[ACTION_NAME_TO_INDEX[action_name]] = True
    return mask


def test_action_masks_follow_action_index_mapping_for_delayed_elevators():
    env = make_env(n_elevators=2)
    env.system.elevators[0].state = "UP"
    env.system.elevators[0].delay = 3
    env.system.elevators[0].current_floor = 2
    env.system.elevators[1].state = "DOWN"
    env.system.elevators[1].delay = 2
    env.system.elevators[1].current_floor = 2

    expected = action_mask_for("UP") + action_mask_for("DOWN")

    assert env.action_masks().tolist() == expected


def test_action_masks_allow_all_actions_without_delay():
    env = make_env(n_elevators=1)
    env.system.elevators[0].state = "UP"
    env.system.elevators[0].delay = 0
    env.system.elevators[0].current_floor = 2

    np.testing.assert_array_equal(
        env.action_masks(),
        np.array([True, True, True], dtype=bool),
    )


def test_action_masks_block_down_on_lowest_floor():
    env = make_env(n_elevators=1)
    env.system.elevators[0].current_floor = 0
    env.system.elevators[0].delay = 0

    mask = env.action_masks()

    assert mask[ACTION_NAME_TO_INDEX["DOWN"]] is np.False_
    assert mask[ACTION_NAME_TO_INDEX["UP"]] is np.True_
    assert mask[ACTION_NAME_TO_INDEX["STANDING"]] is np.True_


def test_action_masks_block_up_on_highest_floor():
    env = make_env(n_elevators=1)
    env.system.elevators[0].current_floor = env.system.elevators[0].max_possible_floor
    env.system.elevators[0].delay = 0

    mask = env.action_masks()

    assert mask[ACTION_NAME_TO_INDEX["UP"]] is np.False_
    assert mask[ACTION_NAME_TO_INDEX["DOWN"]] is np.True_
    assert mask[ACTION_NAME_TO_INDEX["STANDING"]] is np.True_


def test_action_masks_do_not_reenable_out_of_bounds_direction_for_delayed_elevator():
    env = make_env(n_elevators=1)
    env.system.elevators[0].state = "UP"
    env.system.elevators[0].delay = 3
    env.system.elevators[0].current_floor = env.system.elevators[0].max_possible_floor

    mask = env.action_masks()

    assert mask[ACTION_NAME_TO_INDEX["UP"]] is np.False_
