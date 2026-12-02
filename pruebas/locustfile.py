import os
import random
from pathlib import Path
from locust import HttpUser, task, constant

IMAGENES = [(p.name, p.read_bytes()) for p in sorted(
    (Path(__file__).resolve().parents[1] / "datos/imagenes").glob("*.png"))[:12]]


class Editor(HttpUser):
    wait_time = constant(0.1)

    def on_start(self):
        self.client.headers["X-API-Key"] = os.environ["API_KEY"]
        self.client.verify = os.getenv("CERTIFICADO", True)
        self.muestra = random.Random(42)

    @task
    def revisar(self):
        nombre, datos = self.muestra.choice(IMAGENES)
        with self.client.post("/v1/revisiones", files={"archivo": (nombre, datos, "image/png")},
                              catch_response=True, timeout=65) as r:
            if r.status_code == 200 and r.json().get("decision") not in (
                "CORREGIR", "APROBAR", "REVISION_MANUAL"):
                r.failure("Respuesta sin decisión válida")
