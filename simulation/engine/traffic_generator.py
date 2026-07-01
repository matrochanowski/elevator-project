import random
import csv
from pathlib import Path
from collections import defaultdict

from simulation.core.person import Person
from typing import Protocol, Any
from simulation.core.elevator_system import ElevatorSystem
from simulation.config import load_config
from simulation.schema import ConfigSchema, TrafficConfigSchema, TrafficBlock
from simulation.enums import TrafficGeneratorEnum, UpPeakParams, InterfloorParams, DownPeakParams, MixedPeakParams

REPO_DIR = Path(__file__).resolve().parents[2]
SCENARIO_DIR = REPO_DIR / "database" / "scenarios"


class TrafficGeneratorProtocol(Protocol):
    def generate(self, elevator_system: ElevatorSystem, step: int) -> list[Any]:
        ...


class TrafficGenerator:
    def __init__(
            self,
            traffic_config: TrafficConfigSchema,
            scenario_dir: Path | str | None = None,
    ):
        self.traffic_config = traffic_config
        self.scenario_dir = Path(scenario_dir) if scenario_dir is not None else SCENARIO_DIR
        self.scenario_by_step: defaultdict[int, list[tuple[int, int]]] = defaultdict(list)

        generator_type = self.traffic_config.generator_type

        self._generator = {
            TrafficGeneratorEnum.UP_PEAK: generate_up_peak,
            TrafficGeneratorEnum.DOWN_PEAK: generate_down_peak,
            TrafficGeneratorEnum.MIXED_PEAK: generate_mixed_peak,
        }.get(generator_type)

        if generator_type == TrafficGeneratorEnum.FROM_FILE:
            self._load_scenario_file()

    def _load_scenario_file(self):
        params = self.traffic_config.from_file_params

        if params is None:
            raise ValueError(
                "from_file_params must be provided when generator_type is 'from file'."
            )

        path = self.scenario_dir / params.filename

        with open(path, "r", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                step = int(row["step"])
                starting_floor = int(row["starting_floor"])
                desired_floor = int(row["desired_floor"])

                self.scenario_by_step[step].append(
                    (starting_floor, desired_floor)
                )

    def generate(self, elevator_system: ElevatorSystem, step: int):
        if self.traffic_config.generator_type == TrafficGeneratorEnum.FROM_FILE:
            return self.generate_from_file(elevator_system, step)

        if self._generator is None:
            return []

        return self._generator(elevator_system, step, self.traffic_config)

    def generate_from_file(self, elevator_system: ElevatorSystem, step: int):
        passengers = self.scenario_by_step.get(step)
        if not passengers:
            return []

        people_array = elevator_system.people_array
        max_people_floor = elevator_system.max_people_floor
        new_floors = {}

        for starting_floor, desired_floor in passengers:
            person = Person(
                starting_floor=starting_floor,
                desired_floor=desired_floor,
                step=step,
            )

            insert_person(
                people_array,
                starting_floor,
                person,
                max_people_floor,
            )

            new_floors[starting_floor] = None

        return list(new_floors)


class MetaTrafficGenerator:
    def __init__(self, blocks: list[TrafficBlock]):
        if not blocks:
            raise ValueError("Traffic blocks list cannot be empty.")

        self.blocks = blocks
        self.current_block_idx = 0
        self.prepared_blocks = []
        cumulative_steps = 0

        for block in self.blocks:
            cumulative_steps += block.duration_steps

            if block.generator_type == TrafficGeneratorEnum.UP_PEAK:
                func = generate_up_peak
                cfg = TrafficConfigSchema(
                    generator_type=block.generator_type,
                    intensity=block.intensity,
                    up_peak_params=UpPeakParams(),
                    seed=None
                )
            elif block.generator_type == TrafficGeneratorEnum.DOWN_PEAK:
                func = generate_down_peak
                cfg = TrafficConfigSchema(
                    generator_type=block.generator_type,
                    intensity=block.intensity,
                    down_peak_params=DownPeakParams(),
                    seed=None
                )
            elif block.generator_type == TrafficGeneratorEnum.MIXED_PEAK:
                func = generate_mixed_peak
                cfg = TrafficConfigSchema(
                    generator_type=block.generator_type,
                    intensity=block.intensity,
                    mixed_peak_params=MixedPeakParams(),
                    seed=None
                )
            else:
                func = generate_mixed_peak
                cfg = TrafficConfigSchema(
                    generator_type=block.generator_type,
                    intensity=block.intensity,
                    interfloor_params=InterfloorParams(),
                    seed=None
                )

            self.prepared_blocks.append({
                "end_step": cumulative_steps,
                "generate_func": func,
                "config": cfg
            })

    def generate(self, elevator_system: ElevatorSystem, step: int) -> list[Any]:
        while (self.current_block_idx < len(self.prepared_blocks) - 1 and
               step >= self.prepared_blocks[self.current_block_idx]["end_step"]):
            self.current_block_idx += 1

        current_layer = self.prepared_blocks[self.current_block_idx]
        return current_layer["generate_func"](elevator_system, step, current_layer["config"])


# ------------------ helper functions ------------------

def should_generate_passengers(traffic_config: TrafficConfigSchema, step: int) -> bool:
    """Decides whether to generate passengers in this simulation step."""
    if traffic_config.seed is not None:
        random.seed(traffic_config.seed + step)

    intensity = traffic_config.intensity
    if intensity <= 0:
        return False

    rand_threshold = 1 / intensity
    return random.random() < (1 / rand_threshold)


def generate_amount(traffic_config: TrafficConfigSchema) -> int:
    """Determines how many passengers appear in this step."""
    return max(1, int(round(random.expovariate(1.0 / traffic_config.intensity))))


def normalize_distribution(dist: list[float], expected_len: int, name: str) -> list[float]:
    """Validates and normalizes floor probability distribution."""
    if len(dist) != expected_len:
        raise ValueError(f"{name} must have length {expected_len}, but got {len(dist)}.")
    total = sum(dist)
    if total <= 0:
        raise ValueError(f"{name} must have positive weights.")
    return [x / total for x in dist]


def insert_person(people_array, start_floor: int, person: Person, max_people_floor: int):
    """Inserts a person object into the first available slot on a given floor."""
    for i in range(max_people_floor):
        if people_array[start_floor, i] is None:
            people_array[start_floor, i] = person
            break


# --------------- apriori generator --------------

def generate_scenario_apriori(
        n_steps: int,
        scenario_name: str,
        config: ConfigSchema | None = None,
):
    if config is None:
        config = load_config()

    fake_system = ElevatorSystem(config.floors, config.max_people_floor)
    traffic_generator = TrafficGenerator(config.traffic)

    scenario = []

    for step in range(n_steps):
        traffic_generator.generate(fake_system, step)
        pair = 0
        for floor in fake_system.people_array:
            for person in floor:
                person: Person | None
                if person:
                    scenario.append((step, pair,
                                     person.starting_floor,
                                     person.desired_floor))
                    pair += 1
        fake_system = ElevatorSystem(config.floors, config.max_people_floor)

    path = SCENARIO_DIR / scenario_name
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['step', 'pair_number', 'starting_floor', 'desired_floor'])
        writer.writerows(scenario)


# ------------------ generators ------------------

def generate_up_peak(elevator_system: ElevatorSystem, step: int, traffic_config: TrafficConfigSchema):
    people_array = elevator_system.people_array
    max_floor = elevator_system.max_floor
    max_people_floor = elevator_system.max_people_floor

    params = traffic_config.up_peak_params
    if params is None or not should_generate_passengers(traffic_config, step):
        return []

    amount = generate_amount(traffic_config)
    starting_floor = params.arrival_floor
    new_floors_arr = []

    dist = None
    if params.destination_distribution is not None:
        dist = normalize_distribution(params.destination_distribution, max_floor + 1, "destination_distribution")

    for _ in range(amount):
        desired_floor = random.choices(range(max_floor + 1), weights=dist, k=1)[0] if dist else random.randint(0,
                                                                                                               max_floor)
        if desired_floor == starting_floor:
            continue

        person = Person(step=step, starting_floor=starting_floor, desired_floor=desired_floor)
        if starting_floor not in new_floors_arr:
            new_floors_arr.append(starting_floor)
        insert_person(people_array, starting_floor, person, max_people_floor)

    return new_floors_arr


def generate_down_peak(elevator_system: ElevatorSystem, step: int, traffic_config: TrafficConfigSchema):
    people_array = elevator_system.people_array
    max_floor = elevator_system.max_floor
    max_people_floor = elevator_system.max_people_floor

    params = traffic_config.down_peak_params
    if params is None or not should_generate_passengers(traffic_config, step):
        return []

    amount = generate_amount(traffic_config)
    destination_floor = params.destination_floor
    new_floors_arr = []

    dist = None
    if params.origin_distribution is not None:
        dist = normalize_distribution(params.origin_distribution, max_floor + 1, "origin_distribution")

    for _ in range(amount):
        starting_floor = random.choices(range(max_floor + 1), weights=dist, k=1)[0] if dist else random.randint(0,
                                                                                                                max_floor)
        if starting_floor == destination_floor:
            continue

        person = Person(step=step, starting_floor=starting_floor, desired_floor=destination_floor)
        if starting_floor not in new_floors_arr:
            new_floors_arr.append(starting_floor)
        insert_person(people_array, starting_floor, person, max_people_floor)

    return new_floors_arr


def generate_mixed_peak(elevator_system: ElevatorSystem, step: int, traffic_config: TrafficConfigSchema):
    people_array = elevator_system.people_array
    max_floor = elevator_system.max_floor
    max_people_floor = elevator_system.max_people_floor

    params = traffic_config.mixed_peak_params
    if params is None or not should_generate_passengers(traffic_config, step):
        return []

    amount = generate_amount(traffic_config)
    new_floors_arr = []

    ratios = {
        "up": params.up_peak_ratio,
        "down": params.down_peak_ratio,
        "inter": params.interfloor_ratio
    }

    categories = random.choices(
        population=["up", "down", "inter"],
        weights=[ratios["up"], ratios["down"], ratios["inter"]],
        k=amount
    )

    for cat in categories:
        if cat == "up":
            starting_floor = params.arrival_floor
            desired_floor = random.randint(starting_floor + 1, max_floor)
            if desired_floor == starting_floor:
                continue

        elif cat == "down":
            starting_floor = random.randint(1, max_floor)
            if starting_floor == params.destination_floor:
                continue
            desired_floor = params.destination_floor

        else:  # interfloor
            start = random.randint(0, max_floor)
            dest = random.randint(0, max_floor)
            if start == dest:
                continue
            starting_floor = start
            desired_floor = dest

        person = Person(step=step, starting_floor=starting_floor, desired_floor=desired_floor)
        if starting_floor not in new_floors_arr:
            new_floors_arr.append(starting_floor)
        insert_person(people_array, starting_floor, person, max_people_floor)

    return new_floors_arr
