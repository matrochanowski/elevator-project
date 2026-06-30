import pytest

from simulation.engine.simulation_session import SimulationSession
from tests.conftest import FAKE_CONFIG


def test_reset_builds_system_and_resets_step_counter():
    session = SimulationSession(cfg=FAKE_CONFIG)

    system = session.reset()

    assert session.current_step == 0
    assert session.system is system
    assert len(system.elevators) == len(FAKE_CONFIG.elevators)


def test_step_returns_result_and_increments_step():
    session = SimulationSession(cfg=FAKE_CONFIG)
    system = session.reset()

    result = session.step(["STANDING"] * len(system.elevators))

    assert result.system is session.system
    assert result.step == 1
    assert session.current_step == 1
    assert isinstance(result.reward, float)


def test_step_rejects_wrong_number_of_actions():
    session = SimulationSession(cfg=FAKE_CONFIG)
    session.reset()

    with pytest.raises(ValueError, match="Expected"):
        session.step([])


def test_step_rejects_invalid_action_name():
    session = SimulationSession(cfg=FAKE_CONFIG)
    session.reset()

    with pytest.raises(ValueError, match="Invalid elevator actions"):
        session.step(["WAIT"])


def test_default_metrics_are_lightweight():
    session = SimulationSession(cfg=FAKE_CONFIG)
    system = session.reset()

    result = session.step(["STANDING"] * len(system.elevators))

    assert "reward_before" not in result.metrics
    assert "reward_after" not in result.metrics
    assert result.metrics["current_step"] == 1
    assert "people_waiting" in result.metrics
    assert "people_inside" in result.metrics
    assert "passengers_delivered" in result.metrics


def test_metrics_can_include_reward_snapshots_for_debugging():
    session = SimulationSession(
        cfg=FAKE_CONFIG,
        include_reward_snapshots_in_metrics=True,
    )
    system = session.reset()

    result = session.step(["STANDING"] * len(system.elevators))

    assert "reward_before" in result.metrics
    assert "reward_after" in result.metrics
    assert "people_waiting_by_floor" in result.metrics["reward_after"]


def test_step_sets_time_limit_flags_when_max_steps_is_reached():
    cfg = FAKE_CONFIG.model_copy(update={"steps": 1})
    session = SimulationSession(cfg=cfg)
    system = session.reset()

    result = session.step(["STANDING"] * len(system.elevators))

    assert result.time_limit_reached is True
    assert result.episode_finished is True


def test_step_does_not_set_time_limit_before_max_steps():
    cfg = FAKE_CONFIG.model_copy(update={"steps": 2})
    session = SimulationSession(cfg=cfg)
    system = session.reset()

    result = session.step(["STANDING"] * len(system.elevators))

    assert result.time_limit_reached is False
    assert result.episode_finished is False
