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
├── sandbox.py                  # Minimal script that runs a single simulation
├── requirements.txt
├── simulation/
│   ├── config.yaml             # Simulation configuration
│   ├── config.py               
│   ├── schema.py               
│   ├── enums.py                
│   ├── utils.py
│   ├── core/
│   │   ├── elevator.py         # Single elevator
│   │   ├── elevator_system.py  # Building state
│   │   └── person.py           # Passenger
│   ├── engine/
│   │   ├── runner_class.py     # ElevatorSimulation: builds system from config and runs it
│   │   ├── runner.py           # Simulation loop
│   │   ├── step_operator.py    # Applies actions, boards/leaves passengers, advances time
│   │   ├── traffic_generator.py# Passenger generation + a-priori scenario files
│   │   └── utils.py            
│   ├── controller/
│   │   ├── classical/
│   │   │   ├── nearest_car_policy.py
│   │   │   └── collective_control_policy.py
│   │   └── rl/
│   │       └── agent_controller.py  # Applies a trained Q-learning group to a system
│   ├── training/
│   │   ├── config.yaml         # Training hyper-parameters and reward multipliers
│   │   ├── config.py           
│   │   ├── schema.py           
│   │   ├── agents/
│   │   │   └── q_learning_agent.py  # Q-learning agent and multi-agent group
│   │   └── scripts/
│   │       ├── train_q_learning.py  # Training loop
│   │       └── utils/utils.py       
│   ├── analysis/
│   │   ├── logger.py           
│   │   ├── result_analyse.py   
│   │   └── schema.py           
│   ├── visualisation/
│   │   └── renderer.py         # Pygame renderer for live simulation
│   └── gui/                    # PySide6 desktop interface
│       ├── main.py             
│       ├── config.ui / ui_config.py
│       ├── core/               
│       ├── pages/              
│       └── dialogs/            
├── database/
│   ├── models/q_learning/      # Saved Q-learning agent groups (.pkl)
│   ├── logs/                   # Saved simulation results (.pkl)
│   └── scenarios/              # Generated a-priori traffic scenarios (.csv)
└── tests/
    ├── conftest.py             
    └── unit/                   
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

Each simulation step (`simulation/engine/runner.py`) encodes the building state, asks the selected policy for an action per elevator (`UP`, `DOWN`, `STANDING`), applies it in `simulation/engine/step_operator.py` (movement, boarding, passenger generation, time accounting), computes the reward, and optionally renders the result with pygame. Results are saved to `database/logs/` and can be inspected in the **Analysis** page or via `simulation/analysis/result_analyse.py`.

**Traffic** (`simulation/engine/traffic_generator.py`) supports `up-peak`, `down-peak`, `mixed-peak` and `from file` (replay of a saved CSV scenario); `interfloor` and `uniform` exist in the schema but are not implemented.

**Control algorithms**: Nearest Car and Collective Control (classical), and tabular Q-Learning with one agent per elevator. The RL state is binary floor positions, inside floor selections and direction per elevator, plus outside calls; training parameters and the reward function live in `simulation/training/config.yaml` and `simulation/training/scripts/utils/utils.py`.

Tests: `python -m pytest tests`.
