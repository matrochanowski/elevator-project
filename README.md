# Elevator Simulation – Reinforcement Learning Control of Elevators

**Elevator Simulation** is a simulation environment with a graphical interface for studying and training **reinforcement learning (RL)** agents to control an elevator system in a multi-floor building.
The goal of the project is an experimental platform that allows different control algorithms to be compared — both classical ones (e.g. rule-based) and modern machine-learning methods.

---

## Project idea

Managing elevator traffic in buildings with heavy passenger flow is a high-complexity decision problem.
A control system has to minimise passenger waiting time and optimise energy consumption in real time.
**Reinforcement learning (RL)** lets an agent learn optimal strategies by interacting with the environment — in this case, the elevator simulator.

The environment is implemented in Python and allows defining the building parameters, the number of elevators, the control strategy, and observing the agent's behaviour in a GUI.

---

## Project structure

```
elevator-project/
├── sandbox.py                  # Runs a single simulation
├── requirements.txt
├── simulation/
│   ├── config.yaml             # Simulation configuration
│   ├── config.py
│   ├── schema.py
│   ├── enums.py
│   ├── utils.py
│   ├── core/                   # Building model
│   │   ├── elevator.py
│   │   ├── elevator_system.py
│   │   └── person.py
│   ├── engine/                 # Simulation loop and traffic
│   │   ├── step_operator.py    # Applies actions and advances the simulation
│   │   ├── simulation_session.py # Reset/step interface used for training and evaluation
│   │   ├── runner.py
│   │   ├── runner_class.py
│   │   ├── system_factory.py
│   │   ├── actions.py
│   │   ├── traffic_generator.py # Passenger generators and scenario files
│   │   └── utils.py
│   ├── controller/             # Control policies
│   │   ├── classical/
│   │   │   ├── nearest_car_policy.py
│   │   │   └── collective_control_policy.py
│   │   └── rl/
│   │       ├── agent_controller.py
│   │       └── ppo_controller.py
│   ├── training/               # Learning setup
│   │   ├── config.yaml         # Training hyper-parameters and reward weights
│   │   ├── config.py
│   │   ├── schema.py
│   │   ├── agents/
│   │   │   └── q_learning_agent.py
│   │   ├── env.py
│   │   ├── rewards.py          # Reward function
│   │   ├── state_encoding.py   # Observation encoding
│   │   ├── action_masking.py
│   │   ├── state_schema.py
│   │   └── scripts/
│   │       ├── train_q_learning.py
│   │       ├── train_gymnasium.py
│   │       └── utils/
│   ├── analysis/               # Results
│   │   ├── logger.py
│   │   ├── result_analyse.py
│   │   └── schema.py
│   ├── evaluation/             # Policy comparison
│   │   ├── evaluator.py
│   │   └── schema.py
│   ├── visualisation/
│   │   └── renderer.py
│   └── gui/                    # Desktop interface
│       ├── main.py
│       ├── config.ui / ui_config.py
│       ├── core/
│       ├── pages/
│       └── dialogs/
├── database/
│   ├── models/q_learning/
│   ├── models/ppo/
│   ├── logs/
│   └── scenarios/
└── tests/
    ├── conftest.py
    ├── unit/
    └── integration/
```

---

## ⚙️ Setup and running

Requirements:
* Python >=3.13
* git

To run the project locally:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/matrochanowski/elevator-project.git
   cd elevator-project
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate       # Linux/macOS
   venv\Scripts\activate          # Windows
   ```

3. **Install the requirements:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the graphical interface:**
   ```bash
   python simulation/main.py
   ```

---

## How it works

A simulation step encodes the building state, asks the selected policy for an action per elevator (`UP`, `DOWN`, `STANDING`), applies it in `simulation/engine/step_operator.py` (movement, boarding, passenger generation, time accounting) and computes the reward. Steps are driven either by `simulation/engine/runner.py` (with optional pygame rendering) or by `simulation/engine/simulation_session.py`, which packages reset/step, rewards and per-step metrics and is used for training and evaluation. Results are saved to `database/logs/` and can be inspected in the **Analysis** page or via `simulation/analysis/result_analyse.py`.

**Traffic** (`simulation/engine/traffic_generator.py`) supports `up-peak`, `down-peak`, `mixed-peak` and `from file` (replay of a saved CSV scenario); `interfloor` and `uniform` exist in the schema but are not implemented. `MetaTrafficGenerator` switches between generator blocks after a fixed number of steps.

**Control algorithms**: Nearest Car and Collective Control (classical), tabular Q-Learning with one agent per elevator, and PPO through stable-baselines3. The observation is the per-elevator floor position, selected floors and direction, plus outside calls (`simulation/training/state_encoding.py`). Training parameters are in `simulation/training/config.yaml`, the reward function in `simulation/training/rewards.py`.

**Evaluation**: `simulation/evaluation/evaluator.py` runs several policies on the same seed or scenario file and reports completion rate, waiting time statistics, journey time and total reward, with Nearest Car and Collective Control as baselines.

**Optional dependencies**: the Gymnasium wrapper (`simulation/training/env.py`) and PPO require `gymnasium`, `stable-baselines3` and `sb3-contrib`, which are listed but commented out in `requirements.txt`. Everything else runs without them.

Tests: `python -m pytest tests`.
