import numpy as np
from simulation.core.person import Person
from simulation.engine.traffic_generator import insert_person


def make_people_array(n_floors=6, max_per_floor=10):
    return np.full((n_floors, max_per_floor), None, dtype=object)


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
