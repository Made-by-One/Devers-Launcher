import unittest
from devers.connect_api import ConnectAPI
from devers.connect_auth import PairingStore


class RevocationTests(unittest.TestCase):
    def setUp(self):
        self.store = PairingStore()
        self.api = ConnectAPI("test", object(), self.store)

    def pair(self, name):
        request, polling = self.store.request(self.store.offer(), name)
        self.assertTrue(self.store.approve(request))
        return self.store.exchange(polling)

    def test_self_revoke(self):
        device, token = self.pair("Phone")
        other, other_token = self.pair("Tablet")
        self.assertEqual(self.store.devices(), [{"id": device, "name": "Phone"}, {"id": other, "name": "Tablet"}])
        self.assertEqual(self.api.dispatch("POST", "/api/v1/devices/self/revoke", {}, token), (200, {"revoked": True}))
        self.assertIsNone(self.store.authenticate(token))
        self.assertEqual(self.store.authenticate(other_token), other)
        self.assertEqual(self.api.dispatch("POST", "/api/v1/devices/self/revoke", {}, token)[0], 401)

    def test_revoke_all_invalidates_pending(self):
        _, token = self.pair("Phone")
        request, polling = self.store.request(self.store.offer(), "Tablet")
        self.store.approve(request)
        self.store.revoke_all()
        self.assertIsNone(self.store.authenticate(token))
        self.assertIsNone(self.store.exchange(polling))
        self.assertEqual(self.store.devices(), [])

    def test_persistent_credentials(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'devices.json'
            self.store = PairingStore(storage=path)
            device, token = self.pair('Phone')
            self.assertNotIn(token, path.read_text())
            restored = PairingStore(storage=path)
            self.assertEqual(restored.authenticate(token), device)
            self.assertTrue(restored.revoke(device))
            self.assertIsNone(PairingStore(storage=path).authenticate(token))
