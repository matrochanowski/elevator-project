from simulation.core.elevator import Elevator
from simulation.core.elevator_system import ElevatorSystem
from simulation.schema import ConfigSchema


def build_elevator_system(cfg: ConfigSchema) -> ElevatorSystem:
    system = ElevatorSystem(cfg.floors, cfg.max_people_floor)
    system.elevators = [
        Elevator(
            max_people_inside=elevator_cfg.max_people,
            max_possible_floor=cfg.floors,
            starting_floor=elevator_cfg.starting_floor,
            speed=elevator_cfg.speed,
        )
        for elevator_cfg in cfg.elevators
    ]
    return system
