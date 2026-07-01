from sb3_contrib import MaskablePPO
from stable_baselines3.common.env_checker import check_env

from simulation.training.env import ElevatorGymEnv
from simulation.schema import ConfigSchema, TrafficConfigSchema, ElevatorConfigSchema
from simulation.enums import MixedPeakParams, TrafficGeneratorEnum, AlgorithmEnum
from simulation.training.schema import RewardMultipliersSchema

from simulation.evaluation.evaluator import evaluate_policies
from simulation.evaluation.schema import EvaluationPolicySpecSchema

from pathlib import Path


def run_elevator_training():
    mock_config = ConfigSchema(
        floors=6,
        max_people_floor=10,
        steps=3_000,
        elevators=[
            ElevatorConfigSchema(max_people=8, speed=5, starting_floor=0),
            ElevatorConfigSchema(max_people=8, speed=5, starting_floor=0)
        ],
        traffic=TrafficConfigSchema(
            generator_type=TrafficGeneratorEnum.MIXED_PEAK,
            intensity=0.03,
            seed=None,
            mixed_peak_params=MixedPeakParams(
                up_peak_ratio=0.5,
                down_peak_ratio=0.3,
                interfloor_ratio=0.2
            ),
        ),
        visualisation=False,
        algorithm=None
    )

    reward_config = RewardMultipliersSchema(
        reward_pick_up=0.75,
        reward_delivery=1.0,
        penalty_inside=0.75,
        penalty_outside=1.0
    )

    print("Initializing Elevator Environment...")
    env = ElevatorGymEnv(cfg=mock_config, reward_config=reward_config)

    print("Checking environment compatibility with Gymnasium API...")
    check_env(env, warn=True)
    print("Environment check passed successfully!")

    print("Initializing PPO Agent...")
    model = MaskablePPO(
        policy="MlpPolicy",
        env=env,
        verbose=1,
        learning_rate=3e-4,
        ent_coef=0.001,
        gamma=0.9999
    )

    print("Starting training loop...")
    model.learn(total_timesteps=400_000)
    print("Training finished!")

    print("\nRunning evaluation episode...")
    obs, info = env.reset()
    total_reward = 0.0
    evaluation_steps = 0
    done = False

    while not done:
        action_masks = env.action_masks()

        action, _states = model.predict(
            obs,
            action_masks=action_masks,
            deterministic=True
        )

        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        evaluation_steps += 1
        done = terminated or truncated

        env.render()

    print(
        "\nEvaluation Finished. "
        f"Steps: {evaluation_steps}. "
        f"Total Reward: {total_reward:.2f}"
    )

    models_dir = Path(__file__).resolve().parents[3] / "database" / "models" / "ppo"
    models_dir.mkdir(parents=True, exist_ok=True)

    save_name = f"ppo_agent_{env.n_elevators}_{env.cfg.floors}"
    model.save(models_dir / save_name)
    print(f"Saved PPO model as {models_dir / (save_name + '.zip')}")

    evaluate_policies(mock_config,
                      policies=[EvaluationPolicySpecSchema(name="PPO",
                                                            algorithm=AlgorithmEnum.PPO,
                                                            model=save_name)],
                      seeds=[5],
                      pretty_print=True)


if __name__ == "__main__":
    run_elevator_training()
