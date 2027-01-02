import http.client
import subprocess
import sys
import time
import unittest
import urllib.request
import zipfile
import io
import os

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = 18765
        env = dict(os.environ, PORT=str(cls.port))
        cls.proc = subprocess.Popen([sys.executable, "self_service.py"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(40):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{cls.port}/", timeout=.2).close()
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
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/") as r:
            self.assertEqual(r.status, 200)
            self.assertIn(b"CSV", r.read())
    def test_post_csv_zip(self):
        csv_data = b"proveedor,sku,nombre,categoria,especificaciones,costo_anterior,costo_actual,stock,entrega_dias\nDemo,A1,Notebook,Notebook,i5 16 512,100,110,4,2\n"
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("POST", "/procesar?q=notebook", body=csv_data, headers={"Content-Type":"text/csv"})
        r=conn.getresponse()
        self.assertEqual(r.status, 200)
        with zipfile.ZipFile(io.BytesIO(r.read())) as z:
            self.assertIn("alertas.json", z.namelist())
        conn.close()
if __name__ == "__main__":
    unittest.main()
