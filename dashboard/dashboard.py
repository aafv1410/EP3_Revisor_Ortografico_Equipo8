import io
import os
import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageOps

st.set_page_config(page_title="Revisión de afiches", layout="centered")
st.title("Revisión de afiches")
st.write("Dirección de Comunicaciones · Control previo a la publicación")
archivo = st.file_uploader("Selecciona un afiche o banner", type=["png", "jpg", "jpeg"])
if archivo and st.button("Revisar pieza", type="primary"):
    try:
        datos = archivo.getvalue()
        r = requests.post(os.environ["API_URL"] + "/v1/revisiones",
                          headers={"X-API-Key": os.environ["API_KEY"]},
                          files={"archivo": (archivo.name, datos, archivo.type)},
                          timeout=65, verify=os.getenv("CERTIFICADO", True))
        if r.status_code != 200:
            st.error(f"HTTP {r.status_code} · {r.text[:240]}")
            st.stop()
        res = r.json()
        estado = res["decision"]
        {"APROBAR": st.success, "CORREGIR": st.error,
         "REVISION_MANUAL": st.warning}[estado](estado + " · " + res["motivo_decision"])
        pieza = ImageOps.exif_transpose(Image.open(io.BytesIO(datos))).convert("RGB")
        filas = []
        for grupo, color in [("faltas", "#db263f"), ("dudosas", "#d59408")]:
            for item in res[grupo]:
                c = item["caja"]
                x, y = c["x"], c["y"]
                ImageDraw.Draw(pieza).rectangle((x, y, x+c["ancho"], y+c["alto"]), outline=color, width=3)
                filas.append({"Palabra": item["palabra"], "Sugerencia": ", ".join(item.get("sugerencias", [])) or "—",
                              "Motivo": item["motivo"]})
        st.image(pieza, caption=archivo.name)
        if filas:
            st.table(filas)
        st.write("**Texto detectado**", res["texto_detectado"] or "Sin texto legible")
        st.caption(f'{res["resumen"]["palabras_revisadas"]} palabras revisadas · {res["latencia_ms"]} ms · {res["id"]}')
    except requests.RequestException:
        st.error("No se pudo contactar a la API. Comprueba el gateway y su certificado.")
