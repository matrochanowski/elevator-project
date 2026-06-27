from simulation import config

from simulation.core.elevator_system import ElevatorSystem
from simulation.core.elevator import Elevator

from simulation.engine.traffic_generator import TrafficGenerator

from simulation.engine.runner import run_simulation as r_s

from simulation.visualisation.renderer import Renderer

from simulation.schema import ConfigSchema


class ElevatorSimulation():
    def __init__(self, cfg = None):
        if cfg:
            self.cfg = ConfigSchema.model_validate(cfg)
        else:
            self.cfg = config.load_config()
        self.algorithm = self.cfg.algorithm.get_controller(model=self.cfg.model)

    def run_simulation(self):
        building = ElevatorSystem(self.cfg.floors, self.cfg.max_people_floor)
        building.elevators = [Elevator(max_people_inside=elevator.max_people,
                                       max_possible_floor=self.cfg.floors,
                                       speed=elevator.speed) for elevator in self.cfg.elevators]
        renderer_obj = Renderer(self.cfg.floors)
        traffic_generator = TrafficGenerator(config=self.cfg)
        print(r_s(self.cfg.steps, building, self.algorithm, self.cfg.visualisation, renderer_obj, traffic_generator))
