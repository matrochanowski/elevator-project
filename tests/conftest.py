from unittest.mock import patch

from simulation.enums import TrafficGeneratorEnum, AlgorithmEnum, UpPeakParams
from simulation.schema import ConfigSchema, TrafficConfigSchema, ElevatorConfigSchema
from simulation.training.schema import TrainingConfigSchema, RewardMultipliersSchema

FAKE_CONFIG = ConfigSchema(
    floors=5,
    max_people_floor=10,
    steps=100,
    visualisation=False,
    elevators=[ElevatorConfigSchema(max_people=5, speed=5, starting_floor=0)],
    algorithm=AlgorithmEnum.NEAREST_CAR,
    traffic=TrafficConfigSchema(
        generator_type=TrafficGeneratorEnum.UP_PEAK,
        intensity=0.0,
        seed=None,
        up_peak_params=UpPeakParams(arrival_floor=0),
    ),
)

FAKE_TRAINING_CONFIG = TrainingConfigSchema(
    algorithm="q_learning",
    save_name="test",
    episodes=1,
    steps_per_episode=10,
    reward_params=RewardMultipliersSchema(
        penalty_outside=0.02,
        penalty_inside=0.0,
        reward_pick_up=0.8,
        reward_delivery=1.0,
    ),
)

# Pre-import modules with patched configs before pytest collects test files.
# traffic_generator.py and training utils.py execute load_config() at module
# level, so importing them normally would attempt to open files that may not
# exist. We load them here (inside the active patch) so sys.modules caches
# the correctly-configured versions for the entire test session.
with patch("simulation.config.load_config", return_value=FAKE_CONFIG):
    import simulation.engine.traffic_generator
    import simulation.engine.step_operator

with patch(
    "simulation.training.config.load_training_config",
    return_value=FAKE_TRAINING_CONFIG,
):
    import simulation.training.scripts.utils.utils

import pytest
from simulation.core.elevator import Elevator
from simulation.core.elevator_system import ElevatorSystem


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


@pytest.fixture
def system_one_elevator():
    return build_system()


@pytest.fixture
def system_two_elevators():
    return build_system(n_elevators=2)
