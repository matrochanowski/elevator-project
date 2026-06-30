from simulation.core.elevator import Elevator
from simulation.core.elevator_system import ElevatorSystem
from typing import List
from datetime import datetime
import os
import pandas as pd


def visiting_floor(floor_int, elevator: Elevator, elevator_system: ElevatorSystem):
    """
    Execute actions when stopping at a floor
    :param floor_int: Current floor
    :param elevator: Elevator class object
    :param elevator_system: ElevatorSystem class object
    :return:
    """
    people_array, passengers_at_dest = elevator_system.people_array, elevator_system.passengers_at_dest

    # --- PASSENGERS LEAVING ---
    passengers_inside_arr = elevator.people_inside_arr
    passengers_leaving_arr = []
    for passenger_inside in passengers_inside_arr:
        if passenger_inside.desired_floor == floor_int:
            passengers_leaving_arr.append(passenger_inside)
    elevator.leave(passengers_leaving_arr)
    for passenger_left in passengers_leaving_arr:
        passengers_at_dest.append(passenger_left)

    # --- PASSENGERS GETTING IN ---
    floor = people_array[floor_int]
    sorted_floor = sort_passengers(floor)
    space_left = elevator.how_much_space_left()
    passengers_entering_arr = []
    for i in range(min(space_left, len(sorted_floor))):
        if sorted_floor[i] is not None:
            passengers_entering_arr.append(sorted_floor[i])

    if passengers_entering_arr:
        elevator_system.remove_floor_from_requested(floor_int)

    elevator.enter(passengers_entering_arr)

    # deleting boarded passengers from the floor
    for passenger in people_array[floor_int]:
        if passenger in passengers_entering_arr:
            people_array[people_array == passenger] = None

    elevator.delay += elevator.time_at_floor


def how_much_passengers_floor(floor_int, people_array):
    """
    Policz pasażerów na piętrze
    :param floor_int: Aktualne piętro
    :param people_array: Macierz numpy o wymiarach liczba piętra x maksymalna ilość osób w piętrze
    :return:
    """
    count_int = 0
    for passenger in people_array[floor_int]:
        if passenger is not None:
            count_int += 1
    return count_int


def sort_passengers(passengers_array):
    """
    Posortuj pasażerów od najdłużej do najkrócej czekających
    :param passengers_array: Macierz numpy o wymiarach liczba piętra x maksymalna ilość osób w piętrze
    :return:
    """
    # układ: pasażerowie czekający najdłużej od lewej strony wektora
    return sorted(filter(lambda x: x is not None, passengers_array), key=lambda person: person.journey_time,
                  reverse=True)


def how_many_people(people_array, elevators: List[Elevator]):
    people = 0
    for floor in people_array:
        for person in floor:
            if person is not None:
                people += 1
    for elevator in elevators:
        for person in elevator.people_inside_arr:
            if person is not None:
                people += 1

    return people


simulation_log = []
run_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")


def log_simulation_step(step_idx: int, elevator_system):
    """Saves one simulation step to global list simulation_log"""
    global simulation_log

    for elv_id, elv in enumerate(elevator_system.elevators):
        record = {
            "step": step_idx,
            "elevator_id": elv_id,
            "floor": elv.current_floor,
            "state": elv.state,
            "delay": elv.delay,
            "num_inside": len(elv.people_inside_arr),
            "requested_floors": len(elevator_system.requested_floors),
            "waiting_total": sum(len(f) for f in elevator_system.people_array),
        }
        simulation_log.append(record)


def save_simulation_log(output_dir="logs", filename_prefix="run"):
    """Saves logs to Parquet format"""
    global simulation_log, run_timestamp

    if not simulation_log:
        return

    os.makedirs(output_dir, exist_ok=True)
    filename = os.path.join(output_dir, f"{filename_prefix}_{run_timestamp}.parquet")

    df = pd.DataFrame(simulation_log)
    df.to_parquet(filename, index=False, compression="snappy")

    print(f"[LOG] Saved {len(df)} lines to file: {filename}")
