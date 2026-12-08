import unittest
from devers.connect_auth import PairingStore


class PairingTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.store = PairingStore(lambda: self.now)

    def test_approval_and_revocation(self):
        secret = self.store.offer()
        request, poll = self.store.request(secret, "Phone")
        self.assertIsNone(self.store.request(secret, "Replay"))
        self.assertIsNone(self.store.exchange(poll))
        self.assertTrue(self.store.approve(request))
        device, token = self.store.exchange(poll)
        self.assertIsNone(self.store.exchange(poll))
        self.assertEqual(self.store.authenticate(token), device)
        self.assertIsNone(self.store.authenticate("wrong"))
        self.assertTrue(self.store.revoke(device))
        self.assertIsNone(self.store.authenticate(token))

    def test_expired_offer(self):
        secret = self.store.offer()
        self.now = 120
        self.assertIsNone(self.store.request(secret, "Phone"))

    def test_expired_request(self):
        request, poll = self.store.request(self.store.offer(), "Phone")
        self.now = 120
        self.assertFalse(self.store.approve(request))
        self.assertIsNone(self.store.exchange(poll))

    def test_invalid_inputs(self):
        secret = self.store.offer()
        self.assertIsNone(self.store.request(secret, " "))
        self.assertIsNone(self.store.request(None, "Phone"))
        self.assertIsNone(self.store.request("wrong", "Phone"))
        self.assertIsNotNone(self.store.request(secret, "Phone"))


if __name__ == "__main__":
    unittest.main()
