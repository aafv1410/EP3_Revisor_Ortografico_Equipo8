# Revisión ortográfica de afiches y banners

ITY1102 · EP3 · Equipo 8 · Navarrete y Fernandez

La Dirección de Comunicaciones sube una pieza gráfica. El modelo lee el español con Tesseract y propone una decisión con palabras localizadas en la imagen. El equipo editorial conserva la decisión final.

## Iniciar en tres pasos (Windows / PowerShell)

Prerrequisitos: Docker Desktop en modo contenedores Linux, Compose v2 y Python 3 en el equipo. Extraer el ZIP completo, abrir PowerShell dentro de la carpeta que contiene este README. La primera compilación descarga imágenes y dependencias.

1. Crear una clave local única: `python scripts/configurar.py` (en Windows también sirve `py scripts/configurar.py`).
2. Levantar los cuatro servicios: `docker compose up -d --build --wait`.
3. Abrir el dashboard en <http://localhost:8501> y cargar `datos/imagenes/img_013.png`. Pulsar **Revisar pieza**. Repetir con `img_006.png`. Swagger está en <https://localhost:8443/docs> y la salud en <https://localhost:8443/salud>. El navegador pedirá confiar en el certificado local. El dashboard ya confía en su copia pública.

Al terminar: `docker compose down`. Los certificados se conservan en volúmenes locales. Para renovar el certificado de esta demo, detener el proyecto y retirar sus volúmenes con `docker compose down -v`; se generará uno nuevo al iniciar.

## Demostración y contrato

En PowerShell, desde la raíz, con una sola réplica y el límite predeterminado (60 por minuto):

```powershell
docker compose ps
curl.exe -k -i https://localhost:8443/salud
curl.exe -i http://localhost:8081/salud
$clave = ((Get-Content .env | Select-String '^API_KEY=').Line -split '=', 2)[1]
curl.exe -k -H "X-API-Key: $clave" -F "archivo=@datos/imagenes/img_013.png;type=image/png" https://localhost:8443/v1/revisiones
curl.exe -k -i https://localhost:8443/v1/revisiones
docker compose build pruebas
docker compose run --rm --no-deps pruebas python -c "import os, subprocess,sys;sys.exit(subprocess.call([sys.executable,'verificar_contrato.py','--url','https://gateway','--clave',os.environ['API_KEY'],'--limite','60']))"
```

El último comando consume el cupo para comprobar el 429. Esperar 60 segundos antes de seguir con la demo. El verificador entregado usa un certificado autofirmado con comprobación desactivada; el dashboard y Locust validan el certificado. En Swagger, pulsar **Authorize** e introducir el valor local de API_KEY. Evitar mostrar la clave en las capturas. El modelo y la API carecen de puertos públicos directos. Para probar el modelo en la red interna:

```powershell
docker compose run --rm --no-deps pruebas python -c "import requests;print(requests.get('http://modelo:8080/ping').json());print(requests.post('http://modelo:8080/invocations',data=open('datos/imagenes/img_013.png','rb'),headers={'Content-Type':'image/png'}).json())"
```

## Pruebas, métricas y evidencia Docker

```powershell
docker compose run --rm --no-deps pruebas
docker compose run --rm --no-deps pruebas python entrenamiento/evaluar.py --salida evidencias/evaluacion_docker.json
docker compose run --rm --no-deps pruebas python entrenamiento/comparar.py
python scripts/carga_docker.py
```

El último comando tarda varios minutos. Escala API y modelo a 1, 2 y 3, ejecuta Locust con seis usuarios y toma muestras de CPU y memoria con docker stats. Guarda las salidas de Compose, stats, los CSV de Locust y la tabla resumen en `evidencias/docker/`. Al finalizar vuelve a una réplica y al límite normal. Para las capturas solicitadas, abrir otra terminal con `docker stats` durante la carga y ejecutar `docker compose ps`. Verificar el estado de los cuatro servicios antes de la defensa.

La evidencia suministrada se obtuvo en Linux con servicios en procesos separados, gateway NGINX real, TLS y Tesseract en español. El archivo Compose se validó por configuración; la ejecución en Docker Desktop y las capturas de sus contenedores deben verificarse en el equipo que hará la defensa. Los CSV `procesos_*` pertenecen a la medición fuera de contenedores. `resultados/` conserva las mediciones del material docente; `evidencias/` contiene las de esta implementación.

## Mapa del proyecto

| Ruta | Responsabilidad |
|---|---|
| app/api.py | Identidad, cuota, validación, llamada HTTP al modelo, historial y percentiles. |
| app/modelo.py y app/servidor_modelo.py | Modelo entregado, OCR, corrección y servicio /ping e /invocations. |
| modelo/, datos/, entrenamiento/ | Artefactos entrenados, 160 ejemplos etiquetados y scripts de entrenamiento y evaluación. Reentrenar requiere además wordfreq. |
| gateway/, Dockerfile.*, docker-compose.yml | Entrada TLS, despliegue de servicios y perfil opcional de pruebas. |
| dashboard/dashboard.py | Interfaz editorial. Pinta una caja por palabra marcada. |
| pruebas/, verificar_contrato.py | Pruebas pytest, carga Locust y verificador oficial sin modificaciones. |
| evidencias/, docs/ | Mediciones, capturas y entregables para la defensa. |

Se conserva el modelo entrenado del caso. Los pins de FastAPI, Uvicorn y Pillow se alinearon con las versiones utilizadas en las pruebas. El vocabulario del artefacto deriva de **wordfreq**, datos CC BY-SA 4.0 según el paquete docente. Véanse el informe y la licencia de las fuentes en entrenamiento/fuentes/.

## Preparación del repositorio

Subir el contenido de esta carpeta, incluyendo los archivos Docker y los directorios de datos. El ZIP no contiene claves ni certificados privados. Para crear el primer commit desde la raíz: `git init`, `git add .`, `git commit -m "Implementa revisor de piezas gráficas EP3"`. Crear el repositorio vacío en GitHub, copiar su URL y ejecutar `git branch -M main`, `git remote add origin URL_DEL_REPOSITORIO` y `git push -u origin main`. Si es privado, conceder acceso al docente por el mecanismo que indique. Entregar el enlace junto con los dos PDF en AVA.

**Actualizar los PDF con las mediciones de Docker.** Después de que la prueba de carga termine y exista `evidencias/docker/resumen.csv`, ejecutar `python -m pip install reportlab pillow` y `python scripts/generar_documentos.py`. Las versiones con la nueva tabla quedan en `docs/docker_verificado/`. El informe conserva diez páginas y la presentación seis láminas. Para presentar, usar los PDF generados con las mediciones del computador de la defensa.
