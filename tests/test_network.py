import ssl
import unittest
from unittest.mock import patch
from devers.network import ssl_context, secure_urlopen


class NetworkTests(unittest.TestCase):
    def test_context_verifies_certificates_and_hostnames(self):
        context = ssl_context()
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertGreater(context.cert_store_stats()["x509_ca"], 0)

    @patch("devers.network.urllib.request.urlopen")
    def test_transport_uses_verified_context(self, opener):
        secure_urlopen("https://api.github.com/", timeout=7)
        opener.assert_called_once_with("https://api.github.com/", timeout=7,
                                       context=ssl_context())
