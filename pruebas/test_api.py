import io
import secrets
from unittest.mock import patch

import pytest
import requests
from fastapi.testclient import TestClient
from PIL import Image, ImageFilter
from app.api import crear_api, invocar
from app.modelo import RevisorOrtografico


@pytest.fixture(scope="module")
def modelo():
    return RevisorOrtografico.cargar()


@pytest.fixture
def cliente(modelo):
    clave = secrets.token_urlsafe()
    app = crear_api(clave, 20, lambda datos, tipo: modelo.revisar(datos))
    return TestClient(app, headers={"X-API-Key": clave})


def subir(c, datos, tipo="image/png"):
    return c.post("/v1/revisiones", files={"archivo": ("pieza", datos, tipo)})


def test_publicas(cliente):
    for ruta in ("/salud", "/docs", "/openapi.json"):
        assert cliente.get(ruta).status_code == 200


@pytest.mark.parametrize("cabecera", [{}, {"X-API-Key": "incorrecta"}])
def test_autenticacion(cabecera):
    c = TestClient(crear_api(secrets.token_urlsafe(), 20))
    assert c.get("/v1/revisiones", headers=cabecera).status_code == 401


@pytest.mark.parametrize("datos,tipo,codigo", [
    (b"texto","text/plain",415), (b"corrupta","image/png",400),
    (bytes(5*1024*1024+1),"image/png",413)])
def test_validaciones(cliente, datos, tipo, codigo):
    assert subir(cliente, datos, tipo).status_code == codigo


def test_formato_disfrazado(cliente, img_limpia):
    assert subir(cliente, img_limpia.read_bytes(), "image/jpeg").status_code == 415


def test_falta_archivo(cliente):
    assert cliente.post("/v1/revisiones").status_code == 422


def test_historial_metricas(cliente, img_con_falta):
    j = subir(cliente, img_con_falta[0].read_bytes()).json()
    assert j["decision"] == "CORREGIR"
    assert cliente.get("/v1/revisiones").json()[0]["id"] == j["id"]
    m = cliente.get("/v1/metricas").json()
    assert m["muestras"] == 1 and m["latencia_ms"]["p95"] == j["latencia_ms"]


def test_imagen_borrosa(cliente, img_limpia):
    with Image.open(img_limpia) as img:
        buf = io.BytesIO()
        img.filter(ImageFilter.GaussianBlur(35)).save(buf, format="JPEG")
    assert subir(cliente, buf.getvalue(), "image/jpeg").json()["decision"] == "REVISION_MANUAL"


def test_limite():
    clave = secrets.token_hex()
    c = TestClient(crear_api(clave, 1), headers={"X-API-Key": clave})
    assert c.get("/v1/metricas").status_code == 200
    assert c.get("/v1/revisiones").status_code == 429


def test_modelo_caido(img_limpia):
    clave = secrets.token_hex()
    c = TestClient(crear_api(clave, 1, invocar), headers={"X-API-Key": clave})
    with patch("app.api.requests.post", side_effect=requests.Timeout):
        assert subir(c, img_limpia.read_bytes()).status_code == 502
