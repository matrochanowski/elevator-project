import numpy as np
import pytest
from simulation.core.person import Person
from simulation.core.elevator_system import ElevatorSystem
from simulation.engine import traffic_generator as traffic_generator_module
from simulation.engine.traffic_generator import TrafficGenerator, insert_person
from simulation.enums import (
    AlgorithmEnum,
    FromFileParams,
    TrafficGeneratorEnum,
    UpPeakParams,
    UniformParams,
)
from simulation.schema import ConfigSchema, ElevatorConfigSchema, TrafficConfigSchema


def make_people_array(n_floors=6, max_per_floor=10):
    return np.full((n_floors, max_per_floor), None, dtype=object)


def make_config(generator_type=TrafficGeneratorEnum.UP_PEAK, **traffic_overrides):
    traffic_data = {
        "generator_type": generator_type,
        "intensity": 1.0,
        "seed": None,
        "up_peak_params": UpPeakParams(arrival_floor=0),
        "from_file_params": None,
    }
    traffic_data.update(traffic_overrides)

    return ConfigSchema(
        floors=5,
        max_people_floor=10,
        steps=100,
        visualisation=False,
        elevators=[ElevatorConfigSchema(max_people=5, speed=5, starting_floor=0)],
        algorithm=AlgorithmEnum.NEAREST_CAR,
        traffic=TrafficConfigSchema(**traffic_data),
    )


class TestInsertPerson:
    def test_person_placed_on_correct_floor(self):
        people_array = make_people_array()
        person = Person(step=0, starting_floor=2, desired_floor=4)
        insert_person(people_array, 2, person, 10)
        assert people_array[2, 0] is not None

    def test_placed_person_has_correct_desired_floor(self):
        people_array = make_people_array()
        person = Person(step=0, starting_floor=2, desired_floor=4)
        insert_person(people_array, 2, person, 10)
        assert people_array[2, 0].desired_floor == 4

    def test_placed_person_has_correct_starting_floor(self):
        people_array = make_people_array()
        person = Person(step=0, starting_floor=2, desired_floor=4)
        insert_person(people_array, 2, person, 10)
        assert people_array[2, 0].starting_floor == 2

    def test_other_floors_remain_empty(self):
        people_array = make_people_array(n_floors=6)
        person = Person(step=0, starting_floor=2, desired_floor=4)
        insert_person(people_array, 2, person, 10)
        for floor in range(6):
            if floor != 2:
                assert all(slot is None for slot in people_array[floor])

    def test_second_person_placed_in_next_slot(self):
        people_array = make_people_array()
        p1 = Person(step=0, starting_floor=2, desired_floor=3)
        p2 = Person(step=0, starting_floor=2, desired_floor=5)
        insert_person(people_array, 2, p1, 10)
        insert_person(people_array, 2, p2, 10)
        assert people_array[2, 0] is not None
        assert people_array[2, 1] is not None
        assert people_array[2, 1].desired_floor == 5

    def test_full_floor_does_not_overflow(self):
        max_per_floor = 3
        people_array = make_people_array(n_floors=6, max_per_floor=max_per_floor)
        for i in range(max_per_floor):
            people_array[2, i] = Person(step=0, starting_floor=2, desired_floor=i + 1)
        extra = Person(step=0, starting_floor=2, desired_floor=99)
        insert_person(people_array, 2, extra, max_per_floor)
        assert all(people_array[2, i].desired_floor != 99 for i in range(max_per_floor))

    def test_insert_at_floor_zero(self):
        people_array = make_people_array()
        person = Person(step=0, starting_floor=0, desired_floor=3)
        insert_person(people_array, 0, person, 10)
        assert people_array[0, 0].desired_floor == 3

    def test_insert_at_last_floor(self):
        people_array = make_people_array(n_floors=6)
        person = Person(step=0, starting_floor=5, desired_floor=1)
        insert_person(people_array, 5, person, 10)
        assert people_array[5, 0].desired_floor == 1


class TestTrafficGeneratorFromFile:
    def test_scenario_file_is_loaded_as_int_tuples_by_step(self, tmp_path):
        scenario_path = tmp_path / "scenario.csv"
        scenario_path.write_text(
            "step,pair_number,starting_floor,desired_floor\n"
            "0,0,2,0\n"
            "0,1,1,3\n"
            "2,0,4,1\n"
        )
        config = make_config(
            generator_type=TrafficGeneratorEnum.FROM_FILE,
            up_peak_params=None,
            from_file_params=FromFileParams(filename=scenario_path.name),
        )

        generator = TrafficGenerator(config.traffic, scenario_dir=tmp_path)

        assert generator.scenario_by_step[0] == [(2, 0), (1, 3)]
        assert generator.scenario_by_step[2] == [(4, 1)]

    def test_from_file_requires_params(self):
        with pytest.raises(ValueError, match="from_file_params"):
            make_config(
                generator_type=TrafficGeneratorEnum.FROM_FILE,
                up_peak_params=None,
                from_file_params=None,
            )

    def test_generate_from_file_inserts_people_and_preserves_first_floor_order(self, tmp_path):
        scenario_path = tmp_path / "scenario.csv"
        scenario_path.write_text(
            "step,pair_number,starting_floor,desired_floor\n"
            "0,0,2,0\n"
            "0,1,1,3\n"
            "0,2,2,4\n"
        )
        config = make_config(
            generator_type=TrafficGeneratorEnum.FROM_FILE,
            up_peak_params=None,
            from_file_params=FromFileParams(filename=scenario_path.name),
        )
        system = ElevatorSystem(max_floor=5, max_people_per_floor=10)
        generator = TrafficGenerator(config.traffic, scenario_dir=tmp_path)

        new_floors = generator.generate(system, step=0)

        assert new_floors == [2, 1]
        assert system.people_array[2, 0].desired_floor == 0
        assert system.people_array[2, 1].desired_floor == 4
        assert system.people_array[1, 0].desired_floor == 3

    def test_generate_from_file_returns_empty_list_for_step_without_passengers(self, tmp_path):
        scenario_path = tmp_path / "scenario.csv"
        scenario_path.write_text(
            "step,pair_number,starting_floor,desired_floor\n"
            "0,0,2,0\n"
        )
        config = make_config(
            generator_type=TrafficGeneratorEnum.FROM_FILE,
            up_peak_params=None,
            from_file_params=FromFileParams(filename=scenario_path.name),
        )
        system = ElevatorSystem(max_floor=5, max_people_per_floor=10)
        generator = TrafficGenerator(config.traffic, scenario_dir=tmp_path)

        assert generator.generate(system, step=99) == []


class TestTrafficGeneratorDispatch:
    def test_generate_uses_cached_generator_for_configured_type(self, monkeypatch):
        calls = []

        def fake_up_peak(elevator_system, step, traffic_config):
            calls.append((elevator_system, step, traffic_config))
            return [0]

        monkeypatch.setattr(
            traffic_generator_module,
            "generate_up_peak",
            fake_up_peak,
        )
        config = make_config(generator_type=TrafficGeneratorEnum.UP_PEAK)
        system = ElevatorSystem(max_floor=5, max_people_per_floor=10)
        generator = TrafficGenerator(config.traffic)

        assert generator.generate(system, step=3) == [0]
        assert calls == [(system, 3, config.traffic)]

    def test_generate_returns_empty_list_for_unsupported_generator_type(self):
        config = make_config(
            generator_type=TrafficGeneratorEnum.UNIFORM,
            up_peak_params=None,
            uniform_params=UniformParams(),
        )
        system = ElevatorSystem(max_floor=5, max_people_per_floor=10)
        generator = TrafficGenerator(config.traffic)

        assert generator.generate(system, step=0) == []
