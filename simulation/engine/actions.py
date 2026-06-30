from collections.abc import Sequence

import numpy as np


ACTION_UP = "UP"
ACTION_DOWN = "DOWN"
ACTION_STANDING = "STANDING"

ACTION_INDEX_TO_NAME = {
    0: ACTION_UP,
    1: ACTION_DOWN,
    2: ACTION_STANDING,
}

ACTION_NAME_TO_INDEX = {
    name: index
    for index, name in ACTION_INDEX_TO_NAME.items()
}

VALID_ACTIONS = set(ACTION_NAME_TO_INDEX)


def decode_actions(action: int | Sequence[int] | np.ndarray, n_elevators: int) -> list[str]:
    action_array = np.asarray(action, dtype=np.int64)

    if action_array.ndim == 0:
        if n_elevators != 1:
            raise ValueError(
                f"Scalar action is only valid for one elevator, got {n_elevators}."
            )
        action_values = [int(action_array)]
    else:
        action_values = action_array.tolist()

    if len(action_values) != n_elevators:
        raise ValueError(f"Expected {n_elevators} actions, got {len(action_values)}.")

    try:
        return [ACTION_INDEX_TO_NAME[int(value)] for value in action_values]
    except KeyError as exc:
        raise ValueError(f"Invalid action index: {exc.args[0]}.") from exc


def encode_actions(actions: Sequence[str]) -> np.ndarray:
    try:
        return np.asarray(
            [ACTION_NAME_TO_INDEX[action] for action in actions],
            dtype=np.int64,
        )
    except KeyError as exc:
        raise ValueError(f"Invalid action name: {exc.args[0]}.") from exc
