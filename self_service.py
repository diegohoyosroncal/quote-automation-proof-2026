"""Local-only CSV self-service MVP. No payment or customer authentication."""
import csv
import io
import json
import os
import hmac
import base64
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape
from urllib.parse import urlsplit
from motor import construir_catalogo, cotizar
from entitlements import is_active

MAX_BYTES = 1024 * 1024
FIELDS = {"proveedor", "sku", "nombre", "categoria", "especificaciones", "costo_anterior", "costo_actual", "stock", "entrega_dias"}
HTML = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Motor de cotizaciones | Demo local</title><style>body{font:16px system-ui;max-width:650px;margin:8vh auto;padding:20px}input,button{padding:12px;margin:8px 0;max-width:100%}button{cursor:pointer}</style>
<h1>Validador de catálogos CSV</h1><p>Prototipo local sin pagos ni almacenamiento de clientes. No usar datos sensibles.</p>
<form method="post" action="/procesar" enctype="text/plain" id="form">
<label>CSV UTF-8 con encabezados requeridos</label><input type="file" id="file" accept=".csv,text/csv" required>
<label>Clave de suscripción (solo si está habilitada)</label><input id="subscription" type="password" autocomplete="off" placeholder="Clave de acceso"><label>Solicitud de cotización</label><input id="query" value="notebook office i5 16 512" maxlength="200">
<button>Procesar y descargar ZIP</button></form><p id="status"></p>
<script>
document.getElementById('form').onsubmit=async e=>{
e.preventDefault();const f=document.getElementById('file').files[0];
if(!f||f.size>1048576){document.getElementById('status').textContent='CSV inválido o mayor de 1 MiB';return}
const q=document.getElementById('query').value;
const key=document.getElementById('subscription').value;
const response=await fetch('/procesar?q='+encodeURIComponent(q),{method:'POST',headers:{'Content-Type':'text/csv',...(key?{'X-Subscription-Key':key}:{})},body:await f.arrayBuffer()});
if(!response.ok){document.getElementById('status').textContent=response.status===403?'Suscripción no activa o clave incorrecta':(await response.text()||'Acceso denegado');return}
const blob=await response.blob(),a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='resultado.zip';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
document.getElementById('status').textContent='Archivo generado localmente';
};</script></html>"""

def process_csv(raw, query):
    if len(raw) > MAX_BYTES:
        raise ValueError("Archivo demasiado grande")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Se requiere CSV UTF-8") from exc
    reader = csv.DictReader(io.StringIO(content, newline=""))
    if not reader.fieldnames or not FIELDS.issubset(set(reader.fieldnames)):
        raise ValueError("Faltan columnas: " + ", ".join(sorted(FIELDS - set(reader.fieldnames or []))))
    rows = list(reader)
    if len(rows) > 5000:
        raise ValueError("Máximo 5000 filas")
    catalog, errors, changes = construir_catalogo(rows)
    quote = cotizar(catalog, query)
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as z:
        csv_out = io.StringIO()
        writer = csv.DictWriter(csv_out, fieldnames=list(catalog[0]) if catalog else sorted(FIELDS), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(catalog)
        z.writestr("catalogo_validado.csv", csv_out.getvalue())
        z.writestr("alertas.json", json.dumps({"errores":errors,"variaciones":changes}, ensure_ascii=False, indent=2))
        z.writestr("cotizacion_borrador.txt", "BORRADOR NO APROBADO. Verificar precios, stock y condiciones antes de enviar.\n"+quote["mensaje"])
    return output.getvalue()

class Handler(BaseHTTPRequestHandler):
    def authorized(self):
        expected = os.environ.get('DEMO_ACCESS_TOKEN', '')
        if not expected:
            self.send_error(503, 'Access token not configured')
            return False
        supplied = self.headers.get('Authorization', '')
        valid = 'Basic ' + base64.b64encode(('demo:' + expected).encode('utf-8')).decode('ascii')
        if not hmac.compare_digest(supplied.encode('utf-8'), valid.encode('utf-8')):
            self.send_response(401)
            self.send_header('WWW-Authenticate', 'Basic realm="private-demo", charset="UTF-8"')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return False
        return True

    def do_GET(self):
        if not self.authorized():
            return
        if urlsplit(self.path).path != "/":
            self.send_error(404)
            return
        data = HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if not self.authorized():
            return
        if urlsplit(self.path).path != "/procesar":
            self.send_error(404)
            return
        from urllib.parse import parse_qs
        if os.environ.get("REQUIRE_SUBSCRIPTION") == "1":
            key = self.headers.get("X-Subscription-Key", "")
            if not is_active(key):
                self.send_response(403)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            if size < 0 or size > MAX_BYTES:
                raise ValueError("Archivo vacío o mayor de 1 MiB")
            if self.headers.get("Content-Type", "").split(";")[0] != "text/csv":
                raise ValueError("Se requiere Content-Type text/csv")
            query = parse_qs(urlsplit(self.path).query).get("q", ["notebook"])[0][:200]
            data = process_csv(self.rfile.read(size), query)
        except (ValueError, csv.Error) as exc:
            message = str(exc).encode()
            self.send_response(400)
            self.send_header("Content-Length", str(len(message)))
            self.end_headers()
            self.wfile.write(message)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", 'attachment; filename="resultado.zip"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

if __name__ == "__main__":
    host = "127.0.0.1"
    port = int(os.environ.get("PORT", "8765"))
    print(f"Demo local: http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
