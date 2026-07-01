from simulation import enums
from simulation.enums import AlgorithmEnum


def test_ppo_is_model_based_algorithm():
    assert AlgorithmEnum.Q_LEARNING.needs_model is True
    assert AlgorithmEnum.PPO.needs_model is True
    assert AlgorithmEnum.NEAREST_CAR.needs_model is False
    assert AlgorithmEnum.COLLECTIVE_CONTROL.needs_model is False


def test_list_models_uses_algorithm_specific_extensions(tmp_path, monkeypatch):
    models_root = tmp_path / "database" / "models"
    q_learning_dir = models_root / "q_learning"
    ppo_dir = models_root / "ppo"
    q_learning_dir.mkdir(parents=True)
    ppo_dir.mkdir(parents=True)

    (q_learning_dir / "q_agent_1_5.pkl").write_text("", encoding="utf-8")
    (q_learning_dir / "q_agent_1_5.zip").write_text("", encoding="utf-8")
    (ppo_dir / "ppo_agent_1_5.zip").write_text("", encoding="utf-8")
    (ppo_dir / "ppo_agent_1_5.pkl").write_text("", encoding="utf-8")

    monkeypatch.setattr(enums, "PROJECT_ROOT", tmp_path)

    assert AlgorithmEnum.Q_LEARNING.list_models() == ["q_agent_1_5.pkl"]
    assert AlgorithmEnum.PPO.list_models() == ["ppo_agent_1_5.zip"]


def test_list_models_returns_empty_for_algorithms_without_models():
    assert AlgorithmEnum.NEAREST_CAR.list_models() == []
    assert AlgorithmEnum.COLLECTIVE_CONTROL.list_models() == []


def test_ppo_get_controller_returns_policy_callable(tmp_path, monkeypatch):
    import simulation.controller.rl.ppo_controller as ppo_controller

    class FakePPOController:
        model_path = None

        def __init__(self, model_path):
            FakePPOController.model_path = model_path

        def use_agent(self, system):
            return ["STANDING"]

    monkeypatch.setattr(enums, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(ppo_controller, "PPOController", FakePPOController)

    policy = AlgorithmEnum.PPO.get_controller(model="ppo_agent_1_5.zip")

    assert callable(policy)
    assert FakePPOController.model_path == str(
        tmp_path / "database" / "models" / "ppo" / "ppo_agent_1_5.zip"
    )
