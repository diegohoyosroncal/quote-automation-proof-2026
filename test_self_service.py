import csv
import io
import unittest
import zipfile
from self_service import process_csv

HEADER = "proveedor,sku,nombre,categoria,especificaciones,costo_anterior,costo_actual,stock,entrega_dias\n"
ROW = "Demo,A1,Notebook,Notebook,i5 16 512,100,110,4,2\n"

class SelfServiceTests(unittest.TestCase):
    def test_valid_csv_returns_zip(self):
        data = process_csv((HEADER + ROW).encode(), "notebook i5")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(set(archive.namelist()), {"catalogo_validado.csv", "alertas.json", "cotizacion_borrador.txt"})
            self.assertIn("A1", archive.read("catalogo_validado.csv").decode())
    def test_missing_columns_rejected(self):
        with self.assertRaisesRegex(ValueError, "Faltan columnas"):
            process_csv(b"sku,nombre\n1,Demo\n", "notebook")
    def test_bad_encoding_rejected(self):
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            process_csv(b"\xff", "notebook")
    def test_oversized_file_rejected(self):
        with self.assertRaisesRegex(ValueError, "grande"):
            process_csv(b"x" * (1024 * 1024 + 1), "notebook")

if __name__ == "__main__":
    unittest.main()
