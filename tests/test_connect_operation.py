import unittest
from collections import OrderedDict
from types import SimpleNamespace
from unittest.mock import Mock
from devers.connect_qt import QtConnectBackend


class OperationTest(unittest.TestCase):
    def test_one_id_and_one_launch(self):
        w = SimpleNamespace(_extract_pending=False, active_game_key=None, manifests={"demo": {}})
        def start(key, operation_id):
            w._connect_operation_id = operation_id
            w.active_game_key = key
            w._extract_pending = True
        w.play_by_key = Mock(side_effect=start)
        backend = SimpleNamespace(window=w, _seen=OrderedDict(), _id=QtConnectBackend._id)
        args = (backend, "phone", "launch", backend._id("demo"), "request")
        response = QtConnectBackend._command(*args)
        self.assertEqual(response, QtConnectBackend._command(*args))
        w.play_by_key.assert_called_once()
        self.assertEqual(response[1]["operation_id"], QtConnectBackend._operations(backend)[0]["id"])
