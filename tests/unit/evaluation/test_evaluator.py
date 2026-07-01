import pytest

from simulation.enums import AlgorithmEnum
from simulation.evaluation import (
    EvaluationPolicySpecSchema,
    evaluate_policies,
)
from tests.conftest import FAKE_CONFIG


def test_evaluate_policies_runs_default_baselines():
    report = evaluate_policies(
        base_config=FAKE_CONFIG,
        steps=2,
    )

    assert [result.policy.algorithm for result in report.results] == [
        AlgorithmEnum.NEAREST_CAR,
        AlgorithmEnum.COLLECTIVE_CONTROL,
    ]
    assert all(result.metrics.steps_run == 2 for result in report.results)
    assert all(result.metrics.truncated is True for result in report.results)


def test_evaluate_policies_accepts_explicit_policy_without_baselines():
    report = evaluate_policies(
        base_config=FAKE_CONFIG,
        policies=[
            EvaluationPolicySpecSchema(
                name="nearest",
                algorithm=AlgorithmEnum.NEAREST_CAR,
            ),
        ],
        include_baselines=False,
        seeds=[7],
        steps=1,
    )

    assert len(report.results) == 1
    assert report.results[0].policy.name == "nearest"
    assert report.results[0].seed == 7
    assert report.seeds == [7]


def test_evaluate_policies_rejects_model_based_policy_without_model():
    with pytest.raises(ValueError, match="requires a model filename"):
        evaluate_policies(
            base_config=FAKE_CONFIG,
            policies=[
                EvaluationPolicySpecSchema(
                    name="ppo",
                    algorithm=AlgorithmEnum.PPO,
                ),
            ],
            include_baselines=False,
            steps=1,
        )


def test_evaluate_policies_pretty_prints_report(capsys):
    evaluate_policies(
        base_config=FAKE_CONFIG,
        steps=1,
        pretty_print=True,
    )

    captured = capsys.readouterr()

    assert "Evaluation results" in captured.out
    assert "nearest_car" in captured.out
    assert "collective_control" in captured.out
    assert "delivered" in captured.out
