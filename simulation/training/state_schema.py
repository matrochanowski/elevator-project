from typing import List

from pydantic import BaseModel


class ElevatorStateSchema(BaseModel):
    current_floor: int
    chosen_floors: List[int]
    direction: int


class ElevatorSystemStateSchema(BaseModel):
    elevators: List[ElevatorStateSchema]
    external_calls: List[int]


ElevatorState = ElevatorStateSchema
ElevatorSystemState = ElevatorSystemStateSchema
