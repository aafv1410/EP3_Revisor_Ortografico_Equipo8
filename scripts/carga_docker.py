"""Ejecutar desde la raíz con Docker Desktop activo y .env generado."""
import csv
import os
import subprocess
import time
from pathlib import Path

salida = Path("evidencias/docker")
salida.mkdir(parents=True, exist_ok=True)
normal = ["docker", "compose"]
carga = {**os.environ, "LIMITE_POR_MINUTO": "10000"}


def ejecutar(*args, **kwargs):
    return subprocess.run(normal + list(args), check=True, **kwargs)


def escalar(n, entorno):
    ejecutar("up", "-d", "--wait", "--scale", f"modelo={n}", "--scale", f"api={n}", env=entorno)


if __name__ == "__main__":
    ejecutar("build", "pruebas")
    try:
        for n in (1, 2, 3):
            escalar(n, carga)
            time.sleep(6)  # vencimiento de la caché DNS del gateway
            with (salida / f"ps_{n}.txt").open("w") as f:
                ejecutar("ps", stdout=f)
            ids = ejecutar("ps", "-q", "api", "modelo", capture_output=True, text=True).stdout.split()
            cmd = normal + ["run", "--rm", "--no-deps", "pruebas", "locust", "-f", "pruebas/locustfile.py",
                             "--host", "https://gateway", "--headless", "-u", "6", "-r", "6", "-t", "40s",
                             "--csv", f"evidencias/docker/carga_{n}"]
            proc = subprocess.Popen(cmd, env=carga)
            with (salida / f"stats_{n}.txt").open("w") as f:
                while proc.poll() is None:
                    subprocess.run(["docker","stats","--no-stream", *ids], stdout=f, check=True)
                    f.flush()
                    time.sleep(2)
            if proc.returncode:
                raise RuntimeError(f"Locust terminó con código {proc.returncode}. Revise el CSV de fallos.")
        with (salida / "resumen.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["réplicas", "p50_ms", "p95_ms", "p99_ms", "req_s", "errores_pct"])
            for n in (1, 2, 3):
                with (salida / f"carga_{n}_stats.csv").open() as entrada:
                    r = next(r for r in csv.DictReader(entrada) if r["Name"] == "Aggregated")
                w.writerow([n, r["50%"], r["95%"], r["99%"], r["Requests/s"],
                            100 * int(r["Failure Count"]) / int(r["Request Count"])])
    finally:
        escalar(1, os.environ)
