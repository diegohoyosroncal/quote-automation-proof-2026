import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from motor import (
    CATALOGO_FIELDS,
    MARGEN_MIN,
    construir_catalogo,
    cotizar,
    crear_muestra,
    ejecutar,
    escribir_catalogo_csv,
    precio_venta,
    validacion,
)


class MotorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo, cls.errores, cls.cambios = construir_catalogo(crear_muestra())

    def test_diez_proveedores(self):
        self.assertEqual(len({x["proveedor"] for x in self.catalogo}), 10)

    def test_cincuenta_productos(self):
        self.assertEqual(len(self.catalogo), 50)

    def test_precio_respeta_margen(self):
        self.assertTrue(all(x["margen_bruto"] >= MARGEN_MIN for x in self.catalogo))

    def test_precio_invalido(self):
        with self.assertRaises(ValueError):
            precio_venta(0)

    def test_alerta_variacion(self):
        self.assertGreaterEqual(len(self.cambios), 1)

    def test_anomalia_detectada(self):
        self.assertEqual(self.errores[0]["errores"], ["COSTO_NO_VALIDO", "STOCK_NEGATIVO"])

    def test_cotizacion_tres_opciones(self):
        q = cotizar(self.catalogo, "notebook office i5 16/512")
        self.assertEqual(q["estado"], "COTIZACION_DEMO")
        self.assertEqual(len(q["seleccion"]), 3)

    def test_prioridad_stock_antes_que_entrega(self):
        q = cotizar(self.catalogo, "notebook office i5 16/512")
        opts = q["seleccion"]
        self.assertEqual([x["stock"] for x in opts], sorted([x["stock"] for x in opts], reverse=True))

    def test_ninguna_salida_autoriza_envio(self):
        q = cotizar(self.catalogo, "notebook i5 16/512")
        self.assertIn("FICTICIOS", q["mensaje"])

    def test_caso_que_no_hay_stock(self):
        q = cotizar([], "tablet 128")
        self.assertEqual(q["estado"], "SIN_STOCK")

    def test_precio_rechaza_nan_inf_bool_y_margen_invalido(self):
        for bad_cost in (float("nan"), float("inf"), float("-inf"), True, False, "abc", None):
            with self.assertRaises(ValueError):
                precio_venta(bad_cost)
        for bad_margin in (0, 1, -0.1, 1.2, float("nan"), True):
            with self.assertRaises(ValueError):
                precio_venta(100, bad_margin)

    def test_validacion_campos_en_blanco_y_tipos_no_numericos(self):
        fila = {
            "proveedor": "   ",
            "sku": "",
            "nombre": "  ",
            "categoria": "Notebook",
            "especificaciones": "i5",
            "costo_anterior": "no-num",
            "costo_actual": "nan",
            "stock": "1.5",
            "entrega_dias": None,
        }
        errs = validacion(fila)
        self.assertIn("COSTO_NO_VALIDO", errs)
        self.assertIn("STOCK_NO_VALIDO", errs)
        self.assertIn("ENTREGA_INVALIDA", errs)
        self.assertIn("CAMPO_OBLIGATORIO_VACIO", errs)
        self.assertIn("COSTO_ANTERIOR_INVALIDO", errs)

    def test_deteccion_duplicados_proveedor_sku(self):
        base = {
            "proveedor": "Proveedor DEMO 01",
            "sku": "NO-01",
            "nombre": "Office 14",
            "categoria": "Notebook",
            "especificaciones": "i5 16 512 office",
            "costo_anterior": 1800,
            "costo_actual": 1800,
            "stock": 5,
            "entrega_dias": 2,
        }
        dup = {**base, "proveedor": " proveedor demo 01 ", "sku": "no-01", "stock": 9}
        cat, errs, _ = construir_catalogo([base, dup])
        self.assertEqual(len(cat), 1)
        self.assertEqual(cat[0]["stock"], 5)
        self.assertEqual(len(errs), 1)
        self.assertEqual(errs[0]["errores"], ["DUPLICADO_PROVEEDOR_SKU"])

    def test_afinidad_case_insensitive_y_limites_palabra(self):
        catalogo = [
            {
                "proveedor": "P1",
                "sku": "A1",
                "nombre": "Falso Match 5160",
                "categoria": "Notebook",
                "especificaciones": "modelo 5160 basico",
                "stock": 20,
                "entrega_dias": 1,
                "precio_venta": 1200,
                "margen_bruto": 0.20,
            },
            {
                "proveedor": "P2",
                "sku": "A2",
                "nombre": "Real Uppercase I5",
                "categoria": "Notebook",
                "especificaciones": "OFFICE I5 16GB/16 512",
                "stock": 3,
                "entrega_dias": 2,
                "precio_venta": 2200,
                "margen_bruto": 0.18,
            },
        ]
        q = cotizar(catalogo, "notebook office i5 16 512")
        self.assertEqual(q["seleccion"][0]["sku"], "A2")

    def test_cotizacion_desempate_deterministico(self):
        filas = [
            {
                "proveedor": "Proveedor B",
                "sku": "NB-02",
                "nombre": "Laptop B",
                "categoria": "Notebook",
                "especificaciones": "i5 16 512",
                "stock": 5,
                "entrega_dias": 2,
                "precio_venta": 2200,
                "margen_bruto": 0.18,
            },
            {
                "proveedor": "Proveedor A",
                "sku": "NB-01",
                "nombre": "Laptop A",
                "categoria": "Notebook",
                "especificaciones": "i5 16 512",
                "stock": 5,
                "entrega_dias": 2,
                "precio_venta": 2200,
                "margen_bruto": 0.18,
            },
        ]
        q1 = cotizar(filas, "notebook i5 16 512")
        q2 = cotizar(list(reversed(filas)), "notebook i5 16 512")
        self.assertEqual([x["sku"] for x in q1["seleccion"]], ["NB-01", "NB-02"])
        self.assertEqual([x["sku"] for x in q2["seleccion"]], ["NB-01", "NB-02"])

    def test_catalogo_vacio_no_falla_en_escritura_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "catalogo_vacio.csv"
            escribir_catalogo_csv(csv_path, [])
            header = csv_path.read_text(encoding="utf-8-sig").strip().split(",")
            self.assertEqual(header, CATALOGO_FIELDS)

    def test_ejecutar_genera_artefactos_y_hashes_estables_en_recorrida(self):
        with tempfile.TemporaryDirectory() as tmp:
            with redirect_stdout(io.StringIO()):
                log1 = ejecutar(tmp)
                log2 = ejecutar(tmp)
            self.assertEqual(set(log1["salidas_sha256"].keys()), {"alertas_demo.json", "catalogo_demo.csv", "cotizacion_demo.txt"})
            self.assertEqual(log1["salidas_sha256"], log2["salidas_sha256"])
            self.assertEqual(log2["ventas_confirmadas"], 0)
            self.assertEqual(log2["cobros_confirmados"], 0)
            self.assertEqual(log2["clientes_contactados"], 0)
            self.assertTrue(log2["margen_minimo_comprobado"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
