import os
import tempfile
import time
import unittest
from unittest.mock import patch
from entitlements import initialize, is_active, provision_verified

class EntitlementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"ENTITLEMENTS_DB": os.path.join(self.temp.name, "test.db")})
        self.env.start()
        initialize()
    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()
    def test_denies_unknown_and_missing(self):
        self.assertFalse(is_active(""))
        self.assertFalse(is_active("unknown"))
    def test_accepts_only_unexpired_provisioned_key(self):
        key = "a" * 40
        until = int(time.time()) + 3600
        provision_verified("customer-1", key, until, "verified-provider-ref")
        self.assertTrue(is_active(key, now=until-1))
        self.assertFalse(is_active(key, now=until))
        self.assertFalse(is_active("b"*40))
    def test_rejects_unverified_reference(self):
        with self.assertRaises(ValueError):
            provision_verified("customer-1", "a"*40, int(time.time())+3600, "")
    def test_fail_closed_without_db(self):
        with patch.dict(os.environ, {"ENTITLEMENTS_DB": ""}):
            self.assertFalse(is_active("a"*40))
if __name__ == "__main__":
    unittest.main()
