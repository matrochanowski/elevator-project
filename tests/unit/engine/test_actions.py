import numpy as np
import pytest

from simulation.engine.actions import decode_actions, encode_actions


class TestDecodeActions:
    def test_decodes_multi_elevator_action(self):
        assert decode_actions([0, 1, 2], n_elevators=3) == [
            "UP",
            "DOWN",
            "STANDING",
        ]

    def test_decodes_numpy_array(self):
        action = np.asarray([2, 0], dtype=np.int64)

        assert decode_actions(action, n_elevators=2) == ["STANDING", "UP"]

    def test_decodes_scalar_for_single_elevator(self):
        assert decode_actions(1, n_elevators=1) == ["DOWN"]

    def test_rejects_scalar_for_multiple_elevators(self):
        with pytest.raises(ValueError, match="Scalar action"):
            decode_actions(1, n_elevators=2)

    def test_rejects_wrong_action_count(self):
        with pytest.raises(ValueError, match="Expected 2 actions"):
            decode_actions([0], n_elevators=2)

    def test_rejects_unknown_action_index(self):
        with pytest.raises(ValueError, match="Invalid action index"):
            decode_actions([3], n_elevators=1)


class TestEncodeActions:
    def test_encodes_action_names(self):
        encoded = encode_actions(["UP", "STANDING", "DOWN"])

        assert encoded.dtype == np.int64
        assert encoded.tolist() == [0, 2, 1]

    def test_rejects_unknown_action_name(self):
        with pytest.raises(ValueError, match="Invalid action name"):
            encode_actions(["OPEN"])
