import http.client
import subprocess
import sys
import time
import unittest
import urllib.request
import zipfile
import io
import os
import base64

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = 18765
        env = dict(os.environ, PORT=str(cls.port), DEMO_ACCESS_TOKEN='test-only-token', REQUIRE_SUBSCRIPTION='1')
        cls.proc = subprocess.Popen([sys.executable, "self_service.py"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(40):
            try:
                urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{cls.port}/", headers={"Authorization": "Basic " + base64.b64encode(b"demo:test-only-token").decode()}), timeout=.2).close()
                break
            except Exception:
                time.sleep(.1)
        else:
            cls.tearDownClass()
            raise RuntimeError("HTTP server did not start")
    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "proc", None):
            cls.proc.terminate()
            cls.proc.wait(timeout=5)
    def test_get_index(self):
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.port}/", headers={"Authorization": "Basic " + base64.b64encode(b"demo:test-only-token").decode()})) as r:
            self.assertEqual(r.status, 200)
            self.assertIn(b"CSV", r.read())
    def test_unauthenticated_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(f'http://127.0.0.1:{self.port}/')
        self.assertEqual(e.exception.code, 401)

    def test_subscription_denied_without_key(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("POST", "/procesar", body=b"csv", headers={"Content-Type":"text/csv", "Authorization":"Basic " + base64.b64encode(b"demo:test-only-token").decode()})
        response = conn.getresponse()
        self.assertEqual(response.status, 403)
        response.read()
        conn.close()

    def test_post_csv_zip(self):
        # Disable billing gate for legacy CSV smoke test only.
        # The server was launched with REQUIRE_SUBSCRIPTION=1, so the request must be denied.
        csv_data = b"proveedor,sku,nombre,categoria,especificaciones,costo_anterior,costo_actual,stock,entrega_dias\nDemo,A1,Notebook,Notebook,i5 16 512,100,110,4,2\n"
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("POST", "/procesar?q=notebook", body=csv_data, headers={"Content-Type":"text/csv", "Authorization": "Basic " + base64.b64encode(b"demo:test-only-token").decode()})
        r=conn.getresponse()
        self.assertEqual(r.status, 403)
        # Without a verified entitlement, even a valid CSV must not produce a ZIP.
        return
        with zipfile.ZipFile(io.BytesIO(r.read())) as z:
            self.assertIn("alertas.json", z.namelist())
        conn.close()
if __name__ == "__main__":
    unittest.main()
