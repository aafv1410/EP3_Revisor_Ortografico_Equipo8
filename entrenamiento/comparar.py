"""Ablación sobre test: mismas lecturas OCR, sólo cambia la regla de tildes."""
import json
from pathlib import Path
from comun import cargar_etiquetas, ocr_de_todas, calcular_metricas, emparejar
from app.modelo import RevisorOrtografico

raiz = Path(__file__).resolve().parents[1]
datos = raiz / "datos"
revisor = RevisorOrtografico.cargar()
filas = cargar_etiquetas(datos, "test")
ocr = ocr_de_todas(filas, datos)
salida = {}
for razon in (0, 2):
    revisor.params["razon_tilde"] = razon
    salida[str(razon)] = calcular_metricas(revisor, filas, ocr, True)["todas"]
errores = []
for fila in filas:
    res = revisor.revisar_palabras(ocr[fila["archivo"]])
    reales = [s for s in fila["palabras_con_falta"].lower().split("|") if s]
    marcas = [f["palabra"].lower() for f in res["faltas"]]
    pares = emparejar(marcas, reales)
    if len(pares) != len(reales) or len(pares) != len(marcas):
        errores.append(dict(archivo=fila["archivo"], esperado=reales, marcas=marcas,
                            ocr=res["texto_detectado"], etiqueta=fila["texto"], decision=res["decision"]))
salida["errores"] = errores
(raiz / "evidencias/comparacion.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2),encoding="utf-8")
