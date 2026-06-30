from simulation.engine.system_factory import build_elevator_system
from simulation.schema import ElevatorConfigSchema
from tests.conftest import FAKE_CONFIG


def test_build_elevator_system_copies_elevator_config_values():
    cfg = FAKE_CONFIG.model_copy(
        update={
            "elevators": [
                ElevatorConfigSchema(max_people=7, speed=3, starting_floor=2),
                ElevatorConfigSchema(max_people=4, speed=6, starting_floor=1),
            ]
        }
    )

    system = build_elevator_system(cfg)

    assert system.max_floor == cfg.floors
    assert system.max_people_floor == cfg.max_people_floor
    assert len(system.elevators) == 2
    assert system.elevators[0].max_people_inside == 7
    assert system.elevators[0].speed == 3
    assert system.elevators[0].current_floor == 2
    assert system.elevators[1].max_people_inside == 4
    assert system.elevators[1].speed == 6
    assert system.elevators[1].current_floor == 1
