"""Demo: validación y cotización con proveedores ficticios. Sin cuentas externas ni pagos."""
import argparse, csv, datetime, hashlib, json, math, os, re, tempfile, time
from pathlib import Path

SOURCE_URL = "https://www.workana.com/job/desarrollo-de-agente-ia-para-automatizacion-de-ventas-b2b-en-whatsapp-y-google-sheets"
MARGEN_MIN = 0.16
CATALOGO_FIELDS = [
    "proveedor",
    "sku",
    "nombre",
    "categoria",
    "especificaciones",
    "costo_anterior",
    "costo_actual",
    "stock",
    "entrega_dias",
    "precio_venta",
    "margen_bruto",
]
DEMO_OUTPUT_FILES = ("alertas_demo.json", "catalogo_demo.csv", "cotizacion_demo.txt")


def _parse_float(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _parse_int(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if math.isfinite(value) and value.is_integer() else None
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        try:
            return int(s)
        except ValueError:
            return None
    return None


def _atomic_write_text(path, content, encoding="utf-8"):
    path = Path(path)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def crear_muestra():
    rows = []
    familias = [
        ("Office 14 i5 16/512", "Notebook", "i5 16 512 14 office", 1850),
        ("Office 15 i5 16/512", "Notebook", "i5 16 512 15 office", 1990),
        ("Gamer RTX 16/512", "Notebook", "gamer rtx 16 512", 3400),
        ("Tablet 128", "Tablet", "tablet 128", 850),
        ("Accesorio USB-C", "Accesorio", "usbc", 72),
    ]
    for idx in range(10):
        proveedor = f"Proveedor DEMO {idx+1:02d}"
        for j, (nombre, cat, spec, precio) in enumerate(familias):
            sku = f"{cat[:2].upper()}-{j+1:02d}"
            stock = (idx * 3 + j * 5) % 18
            if j == 0 and idx == 1:
                stock = 0
            actual = round(precio + (idx - 5) * 23 + (j * 11), 2)
            anterior = round(actual * (0.79 if idx == 3 and j == 0 else 1.00), 2)
            rows.append({
                "proveedor": proveedor,
                "sku": sku,
                "nombre": nombre,
                "categoria": cat,
                "especificaciones": spec,
                "costo_anterior": anterior,
                "costo_actual": actual,
                "stock": stock,
                "entrega_dias": 1 + (idx + j) % 5,
            })
    rows.append({
        "proveedor": "Proveedor DEMO 99",
        "sku": "INV-00",
        "nombre": "Producto inválido",
        "categoria": "Notebook",
        "especificaciones": "office i5 16 512",
        "costo_anterior": 100,
        "costo_actual": 0,
        "stock": -2,
        "entrega_dias": 1,
    })
    return rows


def precio_venta(costo, margen_min=MARGEN_MIN):
    c = _parse_float(costo)
    m = _parse_float(margen_min)
    if c is None or m is None or c <= 0 or not 0 < m < 1:
        raise ValueError("costo o margen inválido")
    return math.ceil(c / (1 - m) / 10) * 10


def validacion(r):
    problemas = []
    costo_actual = _parse_float(r.get("costo_actual"))
    if costo_actual is None or costo_actual <= 0:
        problemas.append("COSTO_NO_VALIDO")

    stock = _parse_int(r.get("stock"))
    if stock is None:
        problemas.append("STOCK_NO_VALIDO")
    elif stock < 0:
        problemas.append("STOCK_NEGATIVO")

    entrega = _parse_int(r.get("entrega_dias"))
    if entrega is None or entrega < 0:
        problemas.append("ENTREGA_INVALIDA")

    sku = str(r.get("sku") or "").strip()
    nombre = str(r.get("nombre") or "").strip()
    proveedor = str(r.get("proveedor") or "").strip()
    if not sku or not nombre or not proveedor:
        problemas.append("CAMPO_OBLIGATORIO_VACIO")

    raw_anterior = r.get("costo_anterior")
    if raw_anterior is not None and not (isinstance(raw_anterior, str) and not raw_anterior.strip()):
        costo_anterior = _parse_float(raw_anterior)
        if costo_anterior is None or costo_anterior < 0:
            problemas.append("COSTO_ANTERIOR_INVALIDO")
    return problemas


def construir_catalogo(filas):
    correctos = []
    errores = []
    cambios = []
    vistos = set()
    for r in filas:
        err = validacion(r)
        if err:
            errores.append({"proveedor": r.get("proveedor", ""), "sku": r.get("sku", ""), "errores": err})
            continue
        prov_norm = str(r["proveedor"]).strip()
        sku_norm = str(r["sku"]).strip()
        clave = (prov_norm.casefold(), sku_norm.casefold())
        if clave in vistos:
            errores.append({"proveedor": prov_norm, "sku": sku_norm, "errores": ["DUPLICADO_PROVEEDOR_SKU"]})
            continue
        vistos.add(clave)

        old = _parse_float(r.get("costo_anterior")) or 0.0
        new = _parse_float(r["costo_actual"])
        stock = _parse_int(r["stock"])
        entrega_dias = _parse_int(r["entrega_dias"])
        if old > 0 and abs((new - old) / old) >= 0.10:
            cambios.append({
                "proveedor": prov_norm,
                "sku": sku_norm,
                "cambio_porcentual": round((new - old) / old * 100, 2),
                "anterior": old,
                "actual": new,
            })
        venta = precio_venta(new)
        correctos.append({
            **r,
            "proveedor": prov_norm,
            "sku": sku_norm,
            "nombre": str(r["nombre"]).strip(),
            "costo_anterior": old,
            "costo_actual": new,
            "stock": stock,
            "entrega_dias": entrega_dias,
            "precio_venta": venta,
            "margen_bruto": round((venta - new) / venta, 4),
        })
    return correctos, errores, cambios


def extraer_intencion(mensaje):
    text = str(mensaje or "").lower()
    if "notebook" in text or "laptop" in text:
        tipo = "Notebook"
    elif "tablet" in text or "ipad" in text:
        tipo = "Tablet"
    else:
        tipo = "Accesorio"
    requisitos = []
    for tok in ("i5", "16", "512", "office", "gamer", "rtx"):
        if re.search(r"(?<!\w)" + re.escape(tok) + r"(?!\w)", text):
            requisitos.append(tok)
    return tipo, requisitos


def cotizar(catalogo, mensaje):
    categoria, requisitos = extraer_intencion(mensaje)
    candidatos = [r for r in catalogo if r.get("categoria") == categoria and (_parse_int(r.get("stock")) or 0) > 0]

    def afinidad(r):
        spec = str(r.get("especificaciones") or "").lower()
        return sum(int(bool(re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", spec))) for x in requisitos)

    if not candidatos:
        return {"estado": "SIN_STOCK", "mensaje": "No hay productos disponibles en el catálogo DEMO."}
    max_af = max(afinidad(r) for r in candidatos)
    aptos = [r for r in candidatos if afinidad(r) == max_af]
    aptos.sort(
        key=lambda r: (
            -int(r["stock"]),
            int(r["entrega_dias"]),
            -float(r["margen_bruto"]),
            float(r["precio_venta"]),
            str(r["proveedor"]),
            str(r["sku"]),
        )
    )
    elegidos = aptos[:3]
    textos = []
    for ix, r in enumerate(elegidos):
        titulo = "Recomendación" if ix == 0 else f"Alternativa {ix}"
        textos.append(
            f"{titulo}: {r['nombre']} | S/ {r['precio_venta']:.2f} | stock {r['stock']} | entrega {r['entrega_dias']} día(s)."
        )
    return {
        "estado": "COTIZACION_DEMO",
        "requisitos_detectados": requisitos,
        "seleccion": elegidos,
        "mensaje": (
            "Cotización de DEMOSTRACIÓN — PRECIOS Y STOCK FICTICIOS, NO ENVIAR A CLIENTES.\n"
            + "\n".join(textos)
            + "\nCondiciones de pago y entrega sujetas a confirmación."
        ),
    }


def escribir_catalogo_csv(destino_csv, catalogo):
    fieldnames = list(catalogo[0].keys()) if catalogo else list(CATALOGO_FIELDS)
    path = Path(destino_csv)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(catalogo)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def ejecutar(destino):
    t0 = time.perf_counter()
    out = Path(destino)
    out.mkdir(parents=True, exist_ok=True)
    filas = crear_muestra()
    catalogo, errores, cambios = construir_catalogo(filas)
    cot = cotizar(catalogo, "Necesito notebook office i5 16/512, stock inmediato y entrega rápida.")
    escribir_catalogo_csv(out / "catalogo_demo.csv", catalogo)
    _atomic_write_text(
        out / "alertas_demo.json",
        json.dumps({"errores": errores, "cambios_relevantes": cambios}, ensure_ascii=False, indent=2),
    )
    _atomic_write_text(out / "cotizacion_demo.txt", cot["mensaje"])
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    salidas_sha256 = {
        name: hashlib.sha256((out / name).read_bytes()).hexdigest()
        for name in DEMO_OUTPUT_FILES
        if (out / name).is_file()
    }
    log = {
        "ejecutado_utc": now,
        "fuente_demanda_publica": SOURCE_URL,
        "fuente_cotizaciones": "DATOS_SINTETICOS",
        "proveedores_demo": len({r["proveedor"] for r in catalogo}),
        "filas_procesadas": len(filas),
        "filas_validas": len(catalogo),
        "filas_rechazadas": len(errores),
        "alertas_variacion": len(cambios),
        "cotizacion_estado": cot["estado"],
        "opciones_cotizadas": len(cot.get("seleccion", [])),
        "margen_minimo_comprobado": all(r["margen_bruto"] >= MARGEN_MIN for r in catalogo),
        "duracion_segundos": round(time.perf_counter() - t0, 5),
        "salidas_sha256": salidas_sha256,
        "ventas_confirmadas": 0,
        "cobros_confirmados": 0,
        "clientes_contactados": 0,
        "entorno": "DEMO_LOCAL: sin integración con cuentas comerciales, WhatsApp o pagos",
    }
    _atomic_write_text(out / "registro_prueba.json", json.dumps(log, ensure_ascii=False, indent=2))
    print(json.dumps(log, ensure_ascii=False, indent=2))
    return log


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="resultados")
    ejecutar(parser.parse_args().out)
