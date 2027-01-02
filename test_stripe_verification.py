import hashlib
import hmac
import json
import time
import unittest
from stripe_verification import verified_invoice_paid

class StripeVerificationTests(unittest.TestCase):
    def setUp(self):
        self.secret = "whsec_example_only"
        self.now = 1800000000
        self.event = {"id":"evt_example","type":"invoice.paid","livemode":True,
            "data":{"object":{"id":"in_example","livemode":True,"status":"paid",
                "paid":True,"amount_paid":1000,"currency":"usd",
                "subscription":"sub_example","customer":"cus_example"}}}
    def signed(self, event=None, timestamp=None):
        payload = json.dumps(event or self.event).encode()
        t = self.now if timestamp is None else timestamp
        signature = hmac.new(self.secret.encode(), str(t).encode()+b"."+payload, hashlib.sha256).hexdigest()
        return payload, f"t={t},v1={signature}"
    def test_verified_live_paid_invoice(self):
        payload, sig = self.signed()
        result = verified_invoice_paid(payload,sig,self.secret,now=self.now)
        self.assertEqual(result["subscription"], "sub_example")
    def test_rejects_invalid_signature(self):
        payload,sig=self.signed()
        self.assertIsNone(verified_invoice_paid(payload,sig,"wrong",now=self.now))
    def test_rejects_old_signature(self):
        payload,sig=self.signed(timestamp=self.now-301)
        self.assertIsNone(verified_invoice_paid(payload,sig,self.secret,now=self.now))
    def test_rejects_test_mode(self):
        self.event["livemode"]=False
        payload,sig=self.signed()
        self.assertIsNone(verified_invoice_paid(payload,sig,self.secret,now=self.now))
    def test_rejects_unpaid_invoice(self):
        self.event["data"]["object"]["status"]="open"
        payload,sig=self.signed()
        self.assertIsNone(verified_invoice_paid(payload,sig,self.secret,now=self.now))
if __name__ == "__main__":
    unittest.main()
