from simulation.controller.classical.nearest_car_policy import nearest_car_policy
from simulation.engine.runner import run_simulation
from simulation.engine.simulation_session import SimulationSession
from simulation.engine.system_factory import build_elevator_system
from simulation.engine.traffic_generator import TrafficGenerator
from simulation.training.state_encoding import encode_observation
from tests.conftest import FAKE_CONFIG


class NullRenderer:
    WIDTH = 1
    HEIGHT = 1

    def draw(self, screen, system):
        return None


def test_session_runs_multiple_steps_and_returns_observation_compatible_system():
    session = SimulationSession(cfg=FAKE_CONFIG)
    system = session.reset()

    first = session.step(["STANDING"] * len(system.elevators))
    second = session.step(["STANDING"] * len(system.elevators))
    observation = encode_observation(second.system)

    assert first.step == 1
    assert second.step == 2
    assert observation.shape[0] > 0
    assert second.metrics["current_step"] == 2


def test_runner_integrates_policy_operator_and_traffic_generator_without_visualisation():
    system = build_elevator_system(FAKE_CONFIG)
    traffic_generator = TrafficGenerator(traffic_config=FAKE_CONFIG.traffic)

    result = run_simulation(
        steps=3,
        system=system,
        policy=nearest_car_policy,
        visualisation=False,
        renderer=NullRenderer(),
        traffic_generator=traffic_generator,
    )

    assert result is system
    assert len(result.elevators) == len(FAKE_CONFIG.elevators)
    assert result.max_floor == FAKE_CONFIG.floors
