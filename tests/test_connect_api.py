import unittest
from devers.connect_api import ConnectAPI


class Backend:
    capabilities = ["games", "launch"]
    def request_approval(self, request_id, name):
        self.pending = request_id
    def games(self):
        return [{"id": "game1", "title": "Example"}]
    def game(self, game_id):
        return next((g for g in self.games() if g["id"] == game_id), None)
    def operations(self):
        return []
    def events(self):
        return [{"id": "evt1", "title": "Example", "state": "started", "timestamp": 1}]
    def set_favorite(self, device, game_id, favorite):
        return 200, {"id": game_id, "favorite": favorite}
    def command(self, device, action, target, key):
        return 202, {"operation_id": "op1", "action": action}


class APITests(unittest.TestCase):
    def setUp(self):
        self.backend = Backend()
        self.api = ConnectAPI("test", self.backend)

    def test_pair_and_launch(self):
        secret = self.api.pairing.offer()
        status, response = self.api.dispatch("POST", "/api/v1/pair", {"secret": secret, "device_name": "Phone"})
        self.assertEqual(status, 202)
        poll = {"polling_secret": response["polling_secret"]}
        self.assertEqual(self.api.dispatch("POST", "/api/v1/pair/status", poll)[0], 202)
        self.api.pairing.approve(self.backend.pending)
        status, response = self.api.dispatch("POST", "/api/v1/pair/status", poll)
        self.assertEqual(status, 200)
        token = response["token"]
        self.assertEqual(self.api.dispatch("GET", "/api/v1/games", token=token)[1]["games"][0]["id"], "game1")
        self.assertEqual(self.api.dispatch("GET", "/api/v1/events", token=token)[1]["events"][0]["state"], "started")
        self.assertEqual(self.api.dispatch("GET", "/api/v1/events")[0], 401)
        self.assertEqual(self.api.dispatch("POST", "/api/v1/games/game1/launch", {}, token, "key1")[0], 202)
        self.assertEqual(self.api.dispatch("POST", "/api/v1/games/game1/stop", {}, token, "key-stop")[1]["action"], "stop")
        self.assertEqual(self.api.dispatch("POST", "/api/v1/games/game1/favorite", {"favorite": True}, token)[1]["favorite"], True)
        self.assertEqual(self.api.dispatch("POST", "/api/v1/games/game1/favorite", {"favorite": "yes"}, token)[0], 400)
        self.assertEqual(self.api.dispatch("POST", "/api/v1/games/game1/launch", {"command": "bad"}, token, "key2")[0], 400)
        self.api.pairing.revoke(response["device_id"])
        self.assertEqual(self.api.dispatch("GET", "/api/v1/games", token=token)[0], 401)

    def test_public_info_and_private_library(self):
        self.assertEqual(self.api.dispatch("GET", "/api/v1/info")[1]["api_version"], 1)
        self.assertEqual(self.api.dispatch("GET", "/api/v1/games")[0], 401)
        self.assertEqual(self.api.dispatch("POST", "/api/v1/pair", [])[0], 400)


if __name__ == "__main__":
    unittest.main()
