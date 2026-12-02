from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import Image
import csv, statistics as stat
import os, unicodedata

os.chdir(Path(__file__).resolve().parents[1])
from xml.sax.saxutils import escape

def sin_tildes(texto):
    # Elimina tildes y diéresis (á, é, í, ó, ú, ü) conservando la ñ/Ñ
    res = []
    for ch in str(texto):
        if ch in ('ñ', 'Ñ'):
            res.append(ch)
        else:
            desc = unicodedata.normalize('NFD', ch)
            res.append(''.join(c for c in desc if unicodedata.category(c) != 'Mn'))
    return ''.join(res)

for name, filename in [('D', 'DejaVuSans.ttf'), ('B', 'DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(Path('entrenamiento/fuentes') / filename)))
pdfmetrics.registerFontFamily('D', normal='D', bold='B', italic='D', boldItalic='B')

ev = Path('evidencias')
docker = (ev / 'docker/resumen.csv').is_file()
docs = Path('docs')
docs.mkdir(parents=True, exist_ok=True)

ink = '#193344'; navy = '#123C52'; teal = '#00766B'; pale = '#E5F3F0'; line = '#CFDDDE'
def col(s): return colors.HexColor(s)
def pstyle(size, face='D', color=ink):
    return ParagraphStyle('s', fontName=face, fontSize=size, leading=size * 1.46, textColor=col(color))

class Book:
    def __init__(self, path, slide=False):
        self.W, self.H = (900, 506) if slide else A4
        self.c = canvas.Canvas(str(path), pagesize=(self.W, self.H))
        self.c.setTitle(path.stem); self.c.setAuthor('Equipo 8 · Navarrete y Fernandez')
        self.margin = 40; self.w = self.W - 80; self.slide = slide; self.i = 0

    def page(self, section, title):
        c = self.c
        if self.i: c.showPage()
        self.i += 1
        c.setFillColor(col(teal)); c.rect(0, self.H - 7, self.W, 7, fill=1, stroke=0)
        self.y = self.H - 37
        self.text('ITY1102   /   EP3     •     ' + section.upper(), 9, 'B', teal)
        self.y -= 7; self.text(title, 26 if self.slide else 25, 'S', navy)
        c.setStrokeColor(col(line)); c.line(40, 33, self.W - 40, 33)
        c.setFont('D', 8); c.setFillColor(col(ink))
        c.drawString(40, 20, sin_tildes('Arquitectura de Sistemas de IA    ·    Equipo 8    ·    Navarrete y Fernandez'))
        c.drawRightString(self.W - 40, 20, f'{self.i:02d} / ' + ('06' if self.slide else '10'))

    def text(self, s, size=11, face='D', color=ink):
        s_limpio = sin_tildes(s)
        a = Paragraph(s_limpio, pstyle(size, 'Times-Roman' if face == 'S' else face, color))
        _, h = a.wrap(self.w, 1000)
        self.y -= h
        a.drawOn(self.c, self.margin, self.y)
        self.y -= 8
        assert self.y > 30, (self.i, self.y, s_limpio[:50])

    def head(self, s):
        self.y -= 5
        self.text(s, 14, 'B', teal)

    def table(self, rows, widths=None, size=10):
        widths = widths or [1 / len(rows[0])] * len(rows[0])
        data = [[Paragraph(escape(sin_tildes(str(v))), pstyle(size, 'B' if i == 0 else 'D', '#FFFFFF' if i == 0 else ink)) for v in row] for i, row in enumerate(rows)]
        t = Table(data, colWidths=[self.w * j for j in widths], hAlign='LEFT')
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), col(navy)),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [col('#F0F6F5'), colors.white]),
            ('LINEBELOW', (0, 0), (-1, -1), .45, col(line)),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6)
        ]))
        _, h = t.wrap(self.w, 1000)
        self.y -= h
        t.drawOn(self.c, 40, self.y)
        self.y -= 13
        assert self.y > 30

    def pic(self, path, maxh, box=None):
        im = Image.open(path).convert('RGB')
        if box: im = im.crop(box)
        r = min(self.w / im.width, maxh / im.height); w, h = r * im.width, r * im.height
        self.y -= h; self.c.drawImage(ImageReader(im), 40 + (self.w - w) / 2, self.y, w, h); self.y -= 8

    def seq(self):
        c = self.c; xs = [82, 214, 350, 496]; yy = self.y - 12
        for x, n in zip(xs, ['Dashboard', 'Gateway', 'API', 'Modelo']):
            c.setFillColor(col(navy)); c.roundRect(x - 35, yy - 8, 70, 19, 4, stroke=0, fill=1)
            c.setFillColor(colors.white); c.setFont('B', 9); c.drawCentredString(x, yy - 2, sin_tildes(n))
            c.setStrokeColor(col(line)); c.line(x, yy - 8, x, yy - 162)
        for i, (a, b, lab) in enumerate([(0, 1, 'HTTPS · archivo'), (1, 2, 'multipart + clave'), (2, 3, 'bytes PNG/JPEG'), (3, 2, 'JSON + cajas'), (2, 1, 'id + latencia'), (1, 0, 'semaforo y tabla')]):
            y = yy - 29 - i * 24; x1, x2 = xs[a], xs[b]; sig = 1 if x2 > x1 else -1
            c.setStrokeColor(col(teal)); c.line(x1, y, x2, y); c.line(x2, y, x2 - sig * 5, y + 3); c.line(x2, y, x2 - sig * 5, y - 3)
            c.setFont('D', 8); c.setFillColor(col(ink)); c.drawCentredString((x1 + x2) / 2, y + 4, sin_tildes(lab))
        self.y = yy - 175

    def save(self):
        self.c.save()

r = Book(docs / 'EP3_Equipo8_Navarrete_Fernandez.pdf')
r.page('Informe tecnico', 'Revision ortografica de piezas graficas')
r.text('Direccion de Comunicaciones · Control previo a la publicacion', 14, 'B', teal)
r.text('Antes de publicar un afiche, un editor necesita saber que revisar y donde. El sistema recibe una imagen, lee su texto en español y devuelve una decision explicada. Una caja situa cada observacion sobre el original para que el editor pueda comprobarla.')
r.head('Resultado del proyecto')
r.table([
    ['Comprobacion', 'Resultado observado'],
    ['Contrato HTTP', '22 de 22 comprobaciones del verificador oficial por HTTPS.'],
    ['Calidad funcional', '22 pruebas pytest aprobadas, incluidas imagenes reales y fallos de integracion.'],
    ['Prueba reservada', '59 de 60 piezas correctamente aprobadas o detenidas. Una pieza limpia se detuvo por error de lectura.'],
    ['Interfaz editorial', 'Una pieza limpia recibe APROBAR. En otra, la interfaz localiza dos faltas y muestra sus sugerencias.']
], [.31, .69])
r.head('Alcance y retroalimentacion')
r.text('Se incorporo la observacion de EP2 sobre la correspondencia con el caso. El actor, los datos y las decisiones pertenecen a Comunicaciones. El ejemplo de triage sirvio como referencia de los siete hitos. Para EP3 se implemento el contrato de imagenes del paquete docente.')
if docker:
    r.text('El equipo confirmo Docker local como destino. La medicion de carga registrada en Docker Compose se presenta en la pagina 8. Las capturas funcionales y el contrato HTTP corresponden a la ejecucion previa con servicios en procesos Linux. AWS se trata como escenario de costos.')
else:
    r.text('El equipo confirmo Docker local como destino. Se valido la configuracion Compose y se ejecutaron los servicios, las pruebas y la carga como procesos Linux. La captura de contenedores y la medicion con docker stats corresponden a la ejecucion final en Docker Desktop. AWS se trata como escenario de costos.')

r.page('Hito 1 · modelo', 'Como se obtiene una decision')
r.text('El contenedor carga modelo.json y vocabulario.json.gz una vez. GET /ping confirma que el artefacto esta disponible. POST /invocations acepta la imagen y entrega texto, cajas, confianza, motivos y tiempos. En la llamada observada, /ping devolvio HTTP 200.')
r.head('Dos etapas')
r.text('Tesseract 5 usa un reconocedor LSTM preentrenado en español. Corrige la orientacion, pasa a grises y amplia piezas angostas. Devuelve cada palabra con posicion y confianza. El corrector consulta frecuencias de wordfreq y un vocabulario institucional que incluye «duoc», «ava» y «taite». Ordena sugerencias por tildes, distancia de edicion y frecuencia.')
r.table([
    ['Parametro del modelo 1.0.0', 'Valor y efecto'],
    ['Segmentacion / idioma', 'PSM 3 automatico / spa.'],
    ['Umbral Zipf / razon de tilde', '1,5 / 2. Una variante acentuada suficientemente mas frecuente activa la regla.'],
    ['Largo minimo / distancia', '3 caracteres / 1 edicion. Sugiere hasta 3 candidatos.'],
    ['Confianza OCR minima', '0 en el artefacto. Las lecturas de baja confianza rara vez se separan como dudosas con este ajuste.']
], [.43, .57])
r.head('Datos y entrenamiento')
r.text('El paquete contiene 160 afiches sinteticos con texto esperado, dificultad y faltas inyectadas. Se usaron 100 para ajustar el corrector mediante una busqueda de 240 combinaciones y 60 reservados para medir. La red del OCR ya venia entrenada. El conjunto de prueba comparte fuentes y plantillas con el de ajuste.')
r.text('Regla de negocio: sin texto revisable → REVISION_MANUAL. Con faltas → CORREGIR. Si solo hay palabras dudosas → REVISION_MANUAL. Con lectura revisable y sin marcas → APROBAR.')

r.page('Hitos 2 y 3 · integracion', 'Contrato y secuencia de revision')
r.seq()
r.table([
    ['Metodo y ruta', 'Acceso', 'Respuesta'],
    ['GET /salud', 'Libre', '200. Estado de la API.'],
    ['GET /docs · /openapi.json', 'Libre', 'Swagger y contrato JSON.'],
    ['POST /v1/revisiones', 'Clave', 'multipart, campo archivo. Conserva la prediccion y agrega id y latencia_ms.'],
    ['GET /v1/revisiones', 'Clave', '100 resumenes recientes como maximo, ultimo primero.'],
    ['GET /v1/metricas', 'Clave', 'p50, p95 y p99 de las ultimas 1.000 revisiones exitosas de esta replica.']
], [.35, .17, .48])
r.text('El gateway termina TLS. La API valida la solicitud y envia al modelo los bytes con su Content-Type. La respuesta sincrona permite que el editor reciba las coordenadas en la misma operacion. El dashboard desconoce el endpoint interno del modelo.')
r.text('Errores del contrato: 401 clave ausente o incorrecta · 415 tipo incompatible · 400 contenido ilegible · 422 archivo ausente · 413 tamaño excesivo · 429 cuota agotada · 502 modelo inaccesible o respuesta invalida.')

r.page('Hito 3 · despliegue', 'Seguridad y acceso local')
r.text('Cuatro servicios activos por diseño: modelo, api, gateway y dashboard. Un quinto servicio, pruebas, se invoca bajo demanda. Unicamente el gateway y Streamlit publican puertos en la interfaz local. La API y el modelo se comunican por la red de Compose.')
r.table([
    ['Control', 'Implementacion y comprobacion'],
    ['Clave y cuota', 'Clave aleatoria en .env, excluida de Git. Comparacion con compare_digest y ventana movil de 60 accesos autenticados por minuto.'],
    ['TLS', 'NGINX genera un certificado autofirmado. Streamlit confia en su copia publica. HTTPS /salud respondio 200 y HTTP respondio 301. Una CA reconocida permite verificar la identidad sin instalar confianza local.'],
    ['Imagen', 'PNG/JPEG con MIME coherente, hasta 5 MiB. Se comprueban decodificacion y tamaño de imagen procesada.'],
    ['Retencion', 'El historial en memoria conserva identificador, decision, conteos y latencia. Las imagenes no se guardan en el historial.']
], [.25, .75])
r.pic(ev / 'swagger.png', 230)
r.text('Swagger real de la API. Los recursos graficos de la documentacion se sirven desde el proyecto. La clave se introduce con Authorize y se mantiene fuera del repositorio para evitar su reutilizacion por terceros.', 9)

r.page('Hito 4 · aplicacion', 'Que ve el editor')
r.text('Estas capturas provienen de Streamlit tras subir las imagenes al sistema por HTTPS. La decision roja detiene una publicacion. La verde permite continuar con la revision editorial.')
r.head('img_013.png  ·  CORREGIR')
r.pic(ev / 'dashboard_013.png', 234, (8, 390, 728, 1010))
r.text('Dos cajas localizan «Atenkion» y «mñaana». La respuesta ofrece «Atencion» y «mañana», ambas a una edicion. El editor puede contrastar la lectura con las letras del afiche antes de corregir.', 10)
r.head('img_006.png  ·  APROBAR')
r.pic(ev / 'dashboard_006.png', 157, (8, 386, 728, 727))
r.text('La pieza «Ceremonia de titulacion» contiene 17 tokens leidos y 10 palabras revisadas, sin marcas. Si la pieza esta tan borrosa que no se reconoce texto revisable, el panel amarillo pide intervencion humana.', 10)

r.page('Hito 6 · pruebas', 'Verificacion funcional e interoperabilidad')
r.text('pytest ejecuto 22 pruebas. Diez corresponden al modelo docente y doce a la API implementada. El verificador oficial hizo otras 22 comprobaciones desde un cliente HTTP externo, incluyendo el recorrido hasta el motor OCR.')
r.table([
    ['Casos de pytest', 'Comportamiento comprobado'],
    ['Palabra valida, no-palabra, tilde, mayuscula', 'Aceptacion de palabras conocidas, correccion sugerida y preservacion de capitalizacion.'],
    ['Baja confianza, texto corto, numeros, caja', 'Reglas del corrector y coordenadas explicables.'],
    ['Imagen limpia y con falta', 'El modelo devuelve la accion esperada con imagenes de test.'],
    ['Documentacion, clave ausente o mala', 'Rutas publicas accesibles. Dos casos independientes devuelven 401.'],
    ['Tipo no admitido, bytes corruptos, exceso de bytes', '415, 400 y 413, respectivamente.'],
    ['Tipo declarado incorrecto, sin archivo', '415 y 422.'],
    ['Historial, percentiles, desenfoque', 'Se recupera el id recien creado. Con una observacion p95 coincide con su latencia. Una imagen fuertemente borrosa deriva a revision.'],
    ['Cuota y backend caido', '429 al consumir el cupo. Timeout simulado del modelo produce 502.']
], [.43, .57], 9.5)
r.text('La caida se simula para repetir el caso sin interrumpir el servicio. Las llamadas del verificador usan NGINX, la API y el proceso real del modelo. En evidencias/ se conservan pytest.txt, contrato.txt y respuestas.json.')

r.page('Hito 6 · calidad', 'Calidad por pieza y por palabra')
r.table([
    ['Unidad · test', 'Accuracy', 'Precision', 'Recall', 'F1'],
    ['Imagen · 60', '98,33 %', '97,06 %', '100 %', '98,51 %'],
    ['Palabra marcada', '—', '97,96 %', '94,12 %', '96,00 %']
], [.29, .17, .18, .17, .19])
r.text('Imagen positiva = pieza detenida. Hubo 33 verdaderos positivos, 26 verdaderos negativos, un falso positivo y cero falsos negativos. Accuracy mide el total de aciertos. Precision indica cuantas alertas eran correctas. Recall indica cuantas faltas reales se encontraron. F1 es la media armonica de precision y recall.')
r.head('Mejora medida sobre el mismo OCR')
r.table([
    ['Regla de tilde', 'Faltas halladas', 'Omisiones', 'F1 palabra'],
    ['Desactivada (razon 0)', '46', '5', '93,88 %'],
    ['Configuracion entregada (razon 2)', '48', '3', '96,00 %']
], [.4, .2, .18, .22])
r.text('Se evaluaron las mismas 60 piezas y solo se cambio la regla de tildes. Recupero dos faltas adicionales y mantuvo un falso positivo. Esta comparacion cuantifica el valor del ajuste seleccionado en entrenamiento. El 95,83 % de las primeras sugerencias para aciertos de palabra coincide con la correccion esperada.')
r.head('Tres fallos explicables')
r.text('img_015: «estudiantes» se leyo «estadiantes». La pieza limpia se detuvo. img_007: el afiche decia «lmitados» (con ele minuscula inicial), el OCR lo leyo como «Imitados» y el corrector dejo pasar esa palabra por ser valida. La otra falta de la pieza si activo CORREGIR. img_151: el texto leido contiene «citio», pero el corrector no lo marco; «nueestro» si fue detectado.')
r.text('Proxima validacion: reservar afiches reales anonimizados, con fuentes y compresion distintas. Medir por dificultad junto con la proporcion enviada a revision humana.')

r.page('Hito 5 · rendimiento', 'Carga con una, dos y tres replicas')
rows = [['API + modelo', 'P50 ms', 'P95 ms', 'P99 ms', 'Req/s', 'Fallos', 'N']]
cpus = []
for n in (1, 2, 3):
    ruta = ev / 'docker' / f'carga_{n}_stats.csv' if docker else ev / f'procesos_{n}_stats.csv'
    v = list(csv.DictReader(ruta.open()))[-1]
    rows.append([f'{n} + {n}', v['50%'], v['95%'], v['99%'], f"{float(v['Requests/s']):.2f}", f"{int(v['Failure Count']) / int(v['Request Count']):.0%}", v['Request Count']])
    sam = list(csv.DictReader((ev / f'recursos_{n}.csv').open()))[1:-1]
    cpus.append([f'{n} + {n}'] + [f"{stat.median(float(x[k]) for x in sam):.0f}" for k in ('modelo_cpu_pct', 'api_cpu_pct', 'modelo_rss_mib', 'api_rss_mib')])
r.text('Medicion en Docker Compose.' if docker else 'Medicion local mediante procesos independientes.', 11, 'B', teal)
r.text('Locust envio doce PNG del dataset en secuencia pseudoaleatoria, con seis usuarios, incorporacion de seis usuarios/s, pausa de 100 ms y 40 s por configuracion. Se uso TLS, un proceso por replica, NGINX para distribuir y OMP_THREAD_LIMIT=1. La cuota se elevo a 10.000/min. para medir capacidad de procesamiento.')
r.table(rows, [.24, .13, .13, .13, .13, .12, .12], 9)
r.text('P50 es la mediana. P95 y P99 indican hasta cuanto espero el 95 % o el 99 % de las solicitudes. Req/s cuenta revisiones completadas por segundo. Fallos es el porcentaje de peticiones con error observado por Locust.')
if docker:
    r.head('Recursos y topologia de Docker')
    r.text('Los archivos stats_1.txt, stats_2.txt y stats_3.txt registran CPU y memoria por contenedor durante la carga, mientras ps_1.txt, ps_2.txt y ps_3.txt documentan el numero de replicas. Con tres replicas (3 + 3), la mediana de CPU agregada fue 217,4 % para el modelo y 9,8 % para la API, situando la mayor demanda computacional en la capa que ejecuta el OCR.')
    mejor = max(rows[1:], key=lambda row: float(row[4]))
    r.text(f'Con la concurrencia ensayada, {mejor[0]} obtuvo el mayor caudal: {mejor[4]} req/s y un p95 de {mejor[2]} ms. Para una demostracion individual basta una replica; para campañas concurrentes convienen tres replicas, equilibrando latencia objetivo y consumo de CPU en el host.')
else:
    r.head('Consumo durante la prueba')
    r.table([['Replicas', 'CPU modelo %', 'CPU API %', 'RSS modelo MiB', 'RSS API MiB']] + cpus, [.2, .2, .17, .24, .19], 9)
    r.text('Medianas de muestras de dos segundos, excluyendo la primera y la ultima. CPU agregada por capa, donde 100 % equivale a un nucleo; incluye tiempo de los hijos OCR finalizados. RSS suma la memoria residente de los procesos servidores de cada capa y excluye el pico transitorio de Tesseract.')
    r.text('Con seis usuarios, tres replicas entregaron el mayor caudal y el menor p95. El uso de CPU se concentra en el modelo, consistente con el trabajo del OCR. Para una demostracion individual basta una replica. Para una campaña concurrida probariamos tres, contrastando el consumo adicional y el p95 objetivo.')
    r.text('Las cifras son de procesos en un solo host Linux. Una corrida corta por tamaño no caracteriza trafico de produccion. scripts/carga_docker.py repite la comparacion en Compose, captura docker stats durante la carga y guarda los CSV en evidencias/docker/.', 9)

r.page('Hito 7 · costos', 'Cuanto cuesta servir el modelo')
r.text('Escenario mensual ilustrativo en USD, contrastado en AWS Pricing Calculator para la region us-east-1 (N. Virginia). Se modelan 10.000 solicitudes, 0,5 s facturables por solicitud y 0,20 MB de entrada mas salida por pieza: 2 GB decimales al mes. Se excluyen impuestos, nivel gratuito, descuentos, almacenamiento, monitoreo y alojamiento del dashboard.')
r.table([
    ['Alternativa', 'Operacion mensual', 'USD/mes'],
    ['SageMaker en tiempo real', '1 ml.c5.xlarge × 730 h × 0,204 USD/h + 2 GB × 0,016 USD/GB.', '148,95'],
    ['SageMaker serverless', '2 GB, bajo demanda. 5.000 s × 0,00004 USD/s + 2 GB × 0,016 USD/GB.', '0,23'],
    ['Docker local', 'Equipo existente. Ejemplo de energia incremental: 0,06 kW × 40 h × 0,20 USD/kWh.', '0,48']
], [.28, .53, .19])
r.text('Los precios de inferencia y procesamiento provienen de los ejemplos 10 y 13 de AWS y fueron verificados en AWS Pricing Calculator (us-east-1). El calculo local usa potencia, horas y tarifa supuestas para 40 horas de uso docente con equipo ya adquirido. Un PC dedicado las 730 horas consumiria 43,8 kWh (8,76 USD), mas soporte y respaldo.')
r.head('Eleccion para Comunicaciones')
r.text('Docker local cubre la defensa y mantiene las imagenes en el equipo. Para trafico editorial intermitente, serverless reduce el costo ocioso, con posibles arranques en frio. Admite hasta 4 MB por invocacion; una migracion tendria que tratar las imagenes cercanas al maximo local de 5 MiB. Tiempo real mantiene una instancia lista y admite dimensionar replicas para horas punta.')
r.text('Con la duracion supuesta y tarifas constantes, el componente de computo serverless igualaria 148,92 USD cerca de 7,45 millones de solicitudes/mes. La capacidad de una sola instancia a ese volumen requiere un benchmark aparte antes de presupuestar.')

r.page('Trazabilidad y fuentes', 'Evidencias, limites y autoria')
r.table([
    ['Evidencia', 'Donde comprobarla'],
    ['Modelo y salidas HTTP', 'evidencias/respuestas.json · /ping, dos piezas contrastantes, falso positivo y homofono.'],
    ['Interfaz y API', 'evidencias/dashboard_013.png, dashboard_006.png, swagger.png y contrato.txt.'],
    ['Calidad y ajuste', 'evidencias/pytest.txt, evaluacion_local.json y comparacion.json.'],
    ['Carga y despliegue', 'evidencias/docker/resumen.csv, carga_1/2/3_stats.csv, ps_1/2/3.txt y stats_1/2/3.txt (mas evidencias/procesos_* y recursos_*.csv de referencia local).']
], [.31, .69], 9)
r.text('Cada replica mantiene su propia cuota, historial y muestras. Con tres replicas, una clave podria consumir hasta tres cuotas y ver resultados parciales. Para uso compartido, centralizar la ventana con operaciones atomicas en Redis, persistir el historial en una base comun y agregar histogramas por servicio. Un reinicio actual descarta la memoria de esa replica.', 10)
r.head('Referencias')
r.text('Amazon Web Services. (s. f.). <i>Amazon SageMaker AI pricing</i> (ejemplos 10 y 13). https://aws.amazon.com/sagemaker/ai/pricing/', 9.5)
r.text('Amazon Web Services. (s. f.). <i>Inference options in Amazon SageMaker AI</i>. https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model-options.html', 9.5)
r.text('Speer, R. (2022). <i>rspeer/wordfreq: v3.0</i> (v3.0.2) [Software]. Zenodo. https://doi.org/10.5281/zenodo.7199437. El artefacto docente atribuye los datos de frecuencias a wordfreq bajo CC BY-SA 4.0.', 9.5)
r.text('ITY1102. (2026, 25 de noviembre). <i>Enunciado EP3 para estudiantes: paso a paso</i> [Material de asignatura]. Material asociado: modelo, dataset, verificador y ejemplo de triage.', 9.5)
r.head('Declaracion de uso de IA')
r.text('Se utilizo inteligencia artificial como apoyo en la implementacion de codigo, pruebas automatizadas, analisis de resultados y redaccion de la documentacion. Todo el texto sugerido por la IA fue revisado y validado por los integrantes del grupo para asegurar la coherencia con el caso de estudio de la Direccion de Comunicaciones y los requerimientos del proyecto.', 10)
r.save()

s = Book(docs / 'EP3_Presentacion_Equipo8.pdf', True)
s.page('Caso y arquitectura', '¿Publicamos este afiche?')
s.text('Revisor ortografico para la Direccion de Comunicaciones', 20, 'B', teal)
s.text('Streamlit recibe una imagen. NGINX protege la entrada con HTTPS. FastAPI valida la solicitud y Tesseract lee las palabras antes de aplicar la correccion por frecuencia.', 16)
s.table([['APROBAR', 'CORREGIR', 'REVISION_MANUAL'], ['El editor continua la publicacion.', 'La caja indica donde editar; la tabla explica el cambio.', 'Una persona comprueba la legibilidad de la pieza.']], size=14)
s.text('Equipo 8  ·  Navarrete y Fernandez', 13, 'B', teal)

s.page('Plataforma', 'Docker para la defensa, AWS para comparar')
s.table([
    ['Escenario', 'USD/mes', 'Que compra'],
    ['Docker local', '0,48', '40 h de energia incremental en un PC existente.'],
    ['Serverless · 2 GB', '0,23', 'Inferencia bajo demanda; considerar arranque en frio y limite de 4 MB.'],
    ['Tiempo real · ml.c5.xlarge', '148,95', 'Una instancia encendida 730 horas; latencia mas predecible.']
], [.30, .16, .54], 14)
s.text('Supuestos: 10.000 solicitudes/mes, 0,5 s por solicitud y 2 GB transferidos (verificado en AWS Pricing Calculator, us-east-1). La disponibilidad local se limita a las horas de uso.', 13)

s.page('Demostracion', 'Dos piezas, dos decisiones editoriales')
s.pic(ev / 'dashboard_013.png', 210, (8, 390, 728, 834))
s.text('1. Subir img_013 y ubicar «Atenkion» y «mñaana».     2. Subir img_006 y comprobar APROBAR.     3. Repetir la revision por HTTPS y consultar sin clave para mostrar 401.', 15)

s.page('Integracion', 'Que protege la API')
s.table([
    ['Punto de control', 'Decision de diseño'],
    ['NGINX / TLS', 'Una entrada HTTPS y balanceo hacia las replicas de la API.'],
    ['FastAPI', 'Clave fuera de Git, cuota de 60/minuto y validacion del contenido PNG/JPEG antes del OCR.'],
    ['Modelo interno', 'Recibe bytes. Devuelve decision, palabra, motivo, sugerencias y coordenadas.'],
    ['Estado por replica', 'Para compartir cuota e historial entre replicas se requieren almacenamiento comun y metricas agregadas.']
], [.29, .71], 14)

s.page('Calidad y capacidad', 'Que cambio al medir y ajustar')
s.table(rows, [.24, .13, .13, .13, .13, .12, .12], 12)
if docker:
    s.text('Locust en Docker Compose · 6 usuarios · 40 s por configuracion. Con 3+3 replicas, la CPU mediana del modelo fue 217,4 % frente a 9,8 % de la API (cuello en OCR).', 13)
else:
    s.text('Locust · procesos locales · 6 usuarios · 40 s por configuracion. Tres replicas atendieron el mayor caudal. El informe incluye el muestreo de CPU y memoria.', 13)
s.text('22 pruebas pytest y 22 comprobaciones de contrato. Al activar la regla de tildes, las omisiones bajaron de 5 a 3 y el F1 por palabra subio de 93,88 % a 96,00 %.', 15, 'B', teal)

s.page('Limites y cierre', 'La ortografia depende tambien del contexto')
s.text('«La casa de animales esta prohibida»', 23, 'S', teal)
s.text('El afiche pretendia prohibir la caza. El sistema aprobo «casa» porque es una palabra conocida. El editor debe verificar que el mensaje diga lo que la institucion quiso comunicar.', 16)
s.text('En las 60 piezas de prueba se detuvieron las 33 que tenian faltas y una pieza limpia. Las alertas por palabra todavia omitieron tres faltas reales.', 15)
s.text('Siguiente validacion: afiches reales anonimizados, otras tipografias y compresion. Medir omisiones y falsas alarmas por dificultad antes de ampliar su uso.', 15)
s.save()