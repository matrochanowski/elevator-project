from simulation import config

from simulation.engine.traffic_generator import TrafficGenerator

from simulation.engine.runner import run_simulation as r_s
from simulation.engine.system_factory import build_elevator_system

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
        building = build_elevator_system(self.cfg)
        renderer_obj = Renderer(self.cfg.floors)
        traffic_generator = TrafficGenerator(traffic_config=self.cfg.traffic)
        print(r_s(self.cfg.steps, building, self.algorithm, self.cfg.visualisation, renderer_obj, traffic_generator))
