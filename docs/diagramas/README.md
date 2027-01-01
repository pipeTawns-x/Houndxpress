# Diagramas de Hound Express

Seis diagramas interactivos de la plataforma, generados con [Archify](https://github.com/tt-a1i/archify) 3.0.1 (licencia MIT). Cada archivo `.html` es autónomo: se abre en cualquier navegador sin instalar nada, permite acercar, seguir rutas, cambiar a tema oscuro y exportar a PNG, SVG o WebP desde el botón **Exportar**.

> GitHub muestra los `.html` como código. Para explorarlos, descarga el archivo (botón **Raw** o **Download raw file**) y ábrelo en el navegador. Las imágenes de esta página son vistas previas del tema claro.

| Diagrama | Qué muestra | Interactivo |
|---|---|---|
| Arquitectura | Navegador, frontend React, proxy `/api`, API Django, servicios de `tracking`, límite de login y SQLite | [`arquitectura.html`](arquitectura.html) |
| Modelo de datos | `Guide`, `StatusHistory`, `StageTransitionAttempt` y `User` con sus restricciones, los QuerySet que vigilan las escrituras, el UPDATE condicional y los servicios | [`modelo-de-datos.html`](modelo-de-datos.html) |
| Ciclo de vida de una guía | Las cinco etapas en orden estricto, su responsable y la regla de avance, más el alta, los rechazos y el archivo | [`ciclo-de-vida-guia.html`](ciclo-de-vida-guia.html) |
| Secuencia de consultas | Estado de la API, rastreo público, avance de etapa y acceso con límite compartido | [`secuencia-consultas.html`](secuencia-consultas.html) |
| Asistente | Cómo se contesta la pregunta de un cliente con sus propias guías y cómo el lector revisa las páginas de estado | [`asistente.html`](asistente.html) |
| Docker Compose | Los contenedores que levanta `docker compose up`, qué se ve desde fuera, dónde quedan los datos y las herramientas aparte | [`docker.html`](docker.html) |

## Arquitectura

![Arquitectura de Hound Express](img/arquitectura.png)

El frontend y la API se comunican por un proxy `/api` (Vite en desarrollo, nginx en Docker Compose), de modo que el navegador usa un solo origen y no necesita CORS. Las rutas de guías exigen personal con sesión; salud, rastreo público, CSRF e inicio de sesión son públicos. El inicio de sesión de la API y el del admin comparten un límite de 5 intentos por minuto y por IP.

## Modelo de datos

![Modelo de datos de Hound Express](img/modelo-de-datos.png)

La regla de negocio vive en la base y en el modelo: una guía solo avanza registrando la etapa siguiente en `StatusHistory`, que es de solo inserción. Los avances rechazados quedan en `StageTransitionAttempt`, y tanto la API como el admin crean la primera fila con `record_first_stage`. Cada nodo del diagrama enlaza con su código.

## Ciclo de vida de una guía

![Ciclo de vida de una guía](img/ciclo-de-vida-guia.png)

## Secuencia de consultas

![Secuencia de consultas del frontend](img/secuencia-consultas.png)

Todos los mensajes describen código que ya existe. Las respuestas van punteadas.

## Asistente

![Asistente de envíos](img/asistente.png)

Django busca las guías a partir de la cuenta con sesión y redacta todos los datos. El modelo local es opcional: recibe solo el mensaje y devuelve la clave de una de seis aperturas. Si no está, contestan las reglas.

## Docker Compose

![Contenedores de Docker Compose](img/docker.png)

Solo nginx publica un puerto, y únicamente en la computadora. Django no se ve desde fuera, su código se monta como solo lectura y los datos viven en un volumen.

## Patrones y evidencia

Los seis diagramas anotan los patrones que el código usa. Cada patrón lleva una etiqueta honesta: **existe** (está en el código), **framework** (lo da Django o DRF), **analogía** (se parece, pero no es el patrón) o **propuesta** (todavía no existe). Los enlaces apuntan a una versión fija de esta edición, así que no cambian cuando el código evoluciona. Archify verifica las 97 referencias contra esa revisión: 19 en `arquitectura`, 21 en `modelo-de-datos`, 20 en `ciclo-de-vida-guia`, 12 en `secuencia-consultas`, 11 en `docker` y 14 en `asistente`, que cita la versión en la que se escribió.

| Patrón | Etiqueta | Evidencia |
|---|---|---|
| State, forma simple: `Stage` y solo la etapa siguiente | existe | [`models.py:43-48`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/models.py#L43-L48), [`models.py:61-69`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/models.py#L61-L69) |
| Compare-and-set (no es GoF): UPDATE condicional de la etapa | existe | [`models.py:104-108`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/models.py#L104-L108) |
| Facade: casos de uso sobre las invariantes del modelo | existe | [`services.py:1`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/services.py#L1), [`services.py:94-140`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/services.py#L94-L140) |
| Value Object: `TrackingNumber` | existe | [`values.py:19-23`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/values.py#L19-L23) |
| Template Method del framework: `save_base` sobrescrito | framework | [`models.py:220`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/models.py#L220), [`models.py:378`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/models.py#L378) |
| Chain of Responsibility: `MIDDLEWARE` | framework | [`settings.py:151-162`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/config/settings.py#L151-L162) |
| Strategy: renderers y throttles de DRF | framework | [`settings.py:250-266`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/config/settings.py#L250-L266) |
| Proxy de protección: QuerySet que vigila las escrituras | analogía | [`models.py:118`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/models.py#L118), [`models.py:265`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/tracking/models.py#L265) |
| Decorator: el límite envuelve el login del admin | analogía | [`admin_throttle.py:13-28`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/config/admin_throttle.py#L13-L28), [`urls.py:12-13`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/backend/config/urls.py#L12-L13) |
| Facade: la vista del asistente solo llama a `services.answer` | existe | [`views.py:51`](https://github.com/pipeTawns-x/Houndxpress/blob/1c4165825a280502d86601831db5422bf18d0b3f/backend/assistant/api/views.py#L51), [`services.py:154-173`](https://github.com/pipeTawns-x/Houndxpress/blob/1c4165825a280502d86601831db5422bf18d0b3f/backend/assistant/services.py#L154-L173) |
| Value Object: `OrderFacts` y `Answer`, inmutables | existe | [`facts.py:13-24`](https://github.com/pipeTawns-x/Houndxpress/blob/1c4165825a280502d86601831db5422bf18d0b3f/backend/assistant/facts.py#L13-L24), [`services.py:45-51`](https://github.com/pipeTawns-x/Houndxpress/blob/1c4165825a280502d86601831db5422bf18d0b3f/backend/assistant/services.py#L45-L51) |
| Adapter: `choose` oculta la API de Ollama | analogía | [`model_client.py:48-66`](https://github.com/pipeTawns-x/Houndxpress/blob/1c4165825a280502d86601831db5422bf18d0b3f/backend/assistant/model_client.py#L48-L66) |
| Proxy inverso y Sidecar (no son GoF): nginx y `lectores` | existe | [`nginx.conf:40-49`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/frontend/nginx.conf#L40-L49), [`docker-compose.yml:65`](https://github.com/pipeTawns-x/Houndxpress/blob/3c9102113251ae74bbd7e13e1ffa444e5f1c1975/docker-compose.yml#L65) |
| Observer para avisos | propuesta | todavía no existe |

El catálogo de referencia es [refactoring.guru](https://refactoring.guru/es/design-patterns/catalog); se cita, nunca se copia.

## Cómo regenerarlos

Las fuentes son JSON y las produce un script, así que un cambio de arquitectura es un cambio de código revisable.

1. Instala Archify (Node 18 o superior) y un navegador Chromium para su revisión en navegador. Si no lo encuentra solo, indícalo con `ARCHIFY_CHROME=/ruta/al/navegador`. Con `ARCHIFY_UPDATE_CHECK_DISABLED=1` no consulta en internet si hay versiones nuevas.
2. Genera los JSON. `ARCHIFY_HOME` es la carpeta de Archify (la que contiene `bin/` y `examples/`); si Archify está en `.claude/skills/archify`, se puede omitir.

   ```bash
   ARCHIFY_HOME=<carpeta-de-archify> python3 docs/diagramas/fuentes/generar.py
   ```

3. Entrega cada diagrama con las cuatro compuertas de `finalize` en modo `showcase`: validación del esquema, entrega, revisión estricta del HTML y revisión en un navegador real. Todos citan código, así que necesitan `--repo-root` con una copia del repositorio en la revisión que fija `generar.py` (el asistente tiene la suya). Si el código cambia, actualiza en `generar.py` la revisión y las líneas citadas.

   ```bash
   node <carpeta-de-archify>/bin/archify.mjs finalize architecture docs/diagramas/fuentes/arquitectura.json docs/diagramas/arquitectura.html --repo-root <copia-en-la-revisión> --quality showcase --json
   node <carpeta-de-archify>/bin/archify.mjs finalize architecture docs/diagramas/fuentes/modelo-de-datos.json docs/diagramas/modelo-de-datos.html --repo-root <copia-en-la-revisión> --quality showcase --json
   node <carpeta-de-archify>/bin/archify.mjs finalize lifecycle docs/diagramas/fuentes/ciclo-de-vida-guia.json docs/diagramas/ciclo-de-vida-guia.html --repo-root <copia-en-la-revisión> --quality showcase --json
   node <carpeta-de-archify>/bin/archify.mjs finalize sequence docs/diagramas/fuentes/secuencia-consultas.json docs/diagramas/secuencia-consultas.html --repo-root <copia-en-la-revisión> --quality showcase --json
   node <carpeta-de-archify>/bin/archify.mjs finalize sequence docs/diagramas/fuentes/asistente.json docs/diagramas/asistente.html --repo-root <copia-en-la-revisión> --quality showcase --json
   node <carpeta-de-archify>/bin/archify.mjs finalize architecture docs/diagramas/fuentes/docker.json docs/diagramas/docker.html --repo-root <copia-en-la-revisión> --quality showcase --json
   ```

4. Haz la revisión visual de cada uno: `node <carpeta-de-archify>/bin/archify.mjs visual-check docs/diagramas/<nombre>.html --summary --require-provenance --out-dir <carpeta-temporal>`.

Los archivos `*.delivery.json` son la procedencia que liga cada HTML con su fuente. Guardan rutas absolutas, por eso se generan desde una carpeta temporal neutra y no desde una carpeta personal. Si una carpeta de evidencia ya existe de una corrida anterior, usa una nueva con `--out-dir`.

Las vistas previas de `img/` salen del paso 4: es la captura de 2048 × 1320 con tema claro, reducida a 1600 px de ancho. Un solo `finalize` a la vez por carpeta: Archify la bloquea mientras entrega.
