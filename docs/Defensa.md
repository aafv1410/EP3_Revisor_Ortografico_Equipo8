# Defensa del Equipo 8 · 15 minutos

Tener Docker iniciado, una sola réplica, la cuota disponible, dos consolas y el dashboard abierto antes de empezar. Los comandos completos están en el README. En la segunda consola dejar docker stats activo.

| Tiempo | Lámina y acción | Qué explicar |
|---|---|---|
| 0–2 min | 1. Caso y arquitectura | El editor decide si publicar un afiche. Seguir una imagen desde Streamlit hasta Tesseract y de regreso a la pantalla. |
| 2–4 min | 2. Plataforma y costos | Leer los supuestos. Explicar por qué local sirve para la evaluación y qué cambia si Comunicaciones necesita un servicio permanente. |
| 4–8 min | 3. Demo | Mostrar docker compose ps. Subir img_013.png y señalar las cajas de Atenkión y mñaana. Subir img_006.png y contrastar el resultado. Mostrar curl con clave y sin clave. |
| 8–10 min | 4. Integración | Abrir /docs. Mostrar el multipart de entrada, los bytes enviados al modelo y el resumen devuelto. Explicar 401, 429 y 502. |
| 10–13 min | 5. Pruebas y escala | Mostrar pytest, contrato, el CSV de carga y docker stats. Diferenciar p95 de promedio. Explicar cuántos errores reales pierde el sistema por palabra. |
| 13–15 min | 6. Límites y preguntas | Subir datos/demo/casa_por_caza.png. El autor quería prohibir la caza; «casa» existe. Explicar la supervisión humana. |

## Preguntas que conviene poder responder

- **¿Por qué existe una API entre el dashboard y el modelo?** El mismo control de formato, cuota y clave sirve a Streamlit y a otros clientes. Se puede cambiar el motor OCR manteniendo el contrato público.
- **¿Cómo puede haber recall de imagen del 100 % si quedan tres palabras sin detectar?** Una sola falta basta para detener un afiche. En img_007 se marca «Inbita», pero el OCR convierte la otra falta en «Imitados», una palabra conocida.
- **¿Qué pasaría con dos instancias de la API?** Cada una tiene sus 60 accesos por minuto e historial propio. El usuario podría exceder 60 en conjunto. Centralizar la cuota en Redis con expiración atómica y el historial en una base común.
- **¿Cómo ajustar el límite en vivo?** Editar LIMITE_POR_MINUTO en .env. Ejecutar docker compose up -d --force-recreate api y esperar que el gateway actualice DNS. Una cuota muy baja hace que el verificador reciba 429 antes de llegar a los casos de éxito. Restituir 60 para la demo.
- **¿En qué se diferencian p95 y p99?** Son los tiempos bajo los que termina el 95 % o 99 % de las respuestas. Locust incluye la red y la espera del cliente; el endpoint de métricas sólo toma revisiones exitosas de esa réplica.
- **¿Qué está entrenado?** Tesseract ya reconoce texto. El material docente ajustó parámetros de un corrector por frecuencia sobre 100 imágenes, y reservó 60 para evaluar.
- **¿Qué hace la confianza mínima cero?** En la configuración entregada las palabras leídas con confianza no negativa pasan el filtro. Una imagen sin texto revisable sí se deriva a revisión manual. Elevar ese umbral cambia el equilibrio entre falsas correcciones y revisiones humanas.
- **¿Cuándo sería razonable pagar por un endpoint permanente?** Cuando se necesiten latencia predecible, disponibilidad sostenida o entradas superiores al límite serverless. Verificar con tráfico editorial y costos completos antes de migrar.
