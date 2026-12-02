"""Frontera pública del revisor. Un proceso por réplica."""
import io
import os
import secrets
import time
from collections import deque
from math import ceil
from threading import Lock
from uuid import uuid4

import requests
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.security import APIKeyHeader
from PIL import Image

MAX_BYTES = 5 * 1024 * 1024
TIPOS = {"image/png": "PNG", "image/jpeg": "JPEG"}
cabecera = APIKeyHeader(name="X-API-Key", auto_error=False)


def invocar(datos, tipo):
    url = os.getenv("MODELO_URL", "http://modelo:8080") + "/invocations"
    try:
        r = requests.post(url, data=datos, headers={"Content-Type": tipo}, timeout=(3, 55))
        r.raise_for_status()
        resultado = r.json()
        if resultado["decision"] not in {"APROBAR", "CORREGIR", "REVISION_MANUAL"}:
            raise ValueError("Decisión desconocida")
        return resultado
    except (requests.RequestException, KeyError, TypeError, ValueError):
        raise HTTPException(502, "El modelo no entregó una respuesta válida.")


def crear_api(clave, limite, predecir=invocar):
    if not clave or limite < 1:
        raise ValueError("Configure API_KEY y un límite positivo")
    app = FastAPI(title="Revisión de piezas gráficas", version="1.0", docs_url=None, redoc_url=None)
    app.mount("/swagger-assets", StaticFiles(directory=Path(__file__).with_name("swagger")), name="swagger-assets")

    @app.get("/docs", include_in_schema=False)
    def swagger():
        return get_swagger_ui_html(openapi_url="/openapi.json", title="Contrato del revisor",
            swagger_js_url="/swagger-assets/swagger-ui-bundle.js",
            swagger_css_url="/swagger-assets/swagger-ui.css",
            swagger_favicon_url="/swagger-assets/favicon-32x32.png")
    accesos = deque()
    historial = deque(maxlen=100)
    tiempos = deque(maxlen=1000)
    lock = Lock()

    def autorizar(valor=Depends(cabecera)):
        if not secrets.compare_digest((valor or "").encode(), clave.encode()):
            raise HTTPException(401, "Clave ausente o incorrecta")
        with lock:
            ahora = time.monotonic()
            while accesos and accesos[0] <= ahora - 60:
                accesos.popleft()
            if len(accesos) >= limite:
                raise HTTPException(429, "Límite por minuto alcanzado", headers={
                    "Retry-After": str(max(1, ceil(accesos[0] + 60 - ahora)))})
            accesos.append(ahora)

    protegida = [Depends(autorizar)]

    @app.get("/salud")
    def salud():
        return {"estado": "ok"}

    @app.post("/v1/revisiones", dependencies=protegida, responses={
        n: {"description": m} for n, m in [(400,"Imagen inválida"), (401,"Clave inválida"),
        (413,"Imagen demasiado grande"), (415,"Formato incompatible"), (429,"Límite excedido"),
        (502,"Modelo no disponible")]})
    def revisar(archivo: UploadFile = File(...)):
        inicio = time.perf_counter()
        if archivo.content_type not in TIPOS:
            raise HTTPException(415, "Se requiere PNG o JPEG")
        datos = archivo.file.read(MAX_BYTES + 1)
        if len(datos) > MAX_BYTES:
            raise HTTPException(413, "Máximo 5 MiB por imagen")
        try:
            with Image.open(io.BytesIO(datos)) as img:
                if img.format != TIPOS[archivo.content_type]:
                    raise HTTPException(415, "El formato real difiere del declarado")
                img.verify()
            with Image.open(io.BytesIO(datos)) as img:
                # El OCR amplía imágenes angostas hasta 1000 px de ancho.
                w, h = img.size
                if img.getexif().get(274) in (5, 6, 7, 8):
                    w, h = h, w
                if not w or max(1, 1000 / w) ** 2 * w * h > 16000000:
                    raise HTTPException(413, "Resolución excesiva para el OCR")
                img.load()
        except Image.DecompressionBombError:
            raise HTTPException(413, "Resolución excesiva")
        except (OSError, ValueError, SyntaxError):
            raise HTTPException(400, "No se pudo leer la imagen")
        res = predecir(datos, archivo.content_type)
        ms = round(1000 * (time.perf_counter() - inicio), 2)
        res = {**res, "id": str(uuid4()), "latencia_ms": ms}
        with lock:
            historial.appendleft({k: res[k] for k in ("id", "decision", "resumen", "latencia_ms")})
            tiempos.append(ms)
        return res

    @app.get("/v1/revisiones", dependencies=protegida)
    def recientes():
        with lock:
            return list(historial)

    @app.get("/v1/metricas", dependencies=protegida)
    def metricas():
        with lock:
            v = sorted(tiempos)
        return {"muestras": len(v), "latencia_ms": {
            f"p{p}": v[ceil(len(v)*p/100)-1] if v else 0 for p in (50, 95, 99)}}

    return app


def desde_entorno():
    return crear_api(os.environ["API_KEY"], int(os.getenv("LIMITE_POR_MINUTO", "60")))
