# Hound Express: seguimiento de guías

Plataforma para registrar las guías de carga de Hound Express y asegurar que cada una avance por las cinco etapas del proceso, en el orden establecido. El backend es una API en Django; el frontend, una aplicación en React que vive en su propia rama (ver [Ramas](#ramas)).

**Estado actual: API de guías implementada.** Incluye sesiones con CSRF, operaciones de personal, historial inmutable, rastreo público mínimo y salud. Las pruebas locales verifican el contrato; la integración y el despliegue siguen pendientes.

## Estado por fase

| Fase | Alcance | Estado |
|---|---|---|
| 0 · base del proyecto | Proyecto Django con las apps `accounts`, `core` y `tracking`, modelo de usuario propio, punto de salud y CI | Hecha |
| 1 · base de datos | `Guide` y `StatusHistory` (historial de solo inserción) con restricciones en la base, departamento de cada usuario, panel de administración y guías de demostración | Hecha |
| 2 · API | Listado paginado, alta, detalle, avance, archivo lógico, historial y resumen; sesiones con CSRF y rastreo público mínimo | Hecha |
| 3 · integración y despliegue | Frontend conectado a la API y documentación: hecho. Despliegue público: planeado | En curso |

## Qué contiene esta rama

Cada fila existe en el repositorio y se verifica en cada push con GitHub Actions.

| Capacidad | Evidencia |
|---|---|
| Proyecto Django con `manage.py` y las apps `accounts`, `core` y `tracking` | `INSTALLED_APPS` en [`backend/config/settings.py`](backend/config/settings.py) |
| Modelo de usuario propio, creado antes de la primera migración, con el departamento del personal | [`backend/accounts/models.py`](backend/accounts/models.py), [`backend/accounts/migrations/`](backend/accounts/migrations/) |
| Guías y historial de etapas de solo inserción, con restricciones en la base | [`backend/tracking/models.py`](backend/tracking/models.py), [`backend/tracking/migrations/`](backend/tracking/migrations/), [`backend/tracking/tests/test_models.py`](backend/tracking/tests/test_models.py) |
| Panel de administración de guías con el historial en solo lectura | [`backend/tracking/admin.py`](backend/tracking/admin.py) |
| API DRF: salud, guías de personal, alias compatibles y rastreo público de 1 a 10 números | [`backend/tracking/api/urls.py`](backend/tracking/api/urls.py), [`backend/tracking/tests/test_api.py`](backend/tracking/tests/test_api.py), [`backend/core/views.py`](backend/core/views.py) |
| Autenticación por sesión: `csrf` (cuerpo `csrfToken`), `login`, `logout` y `me`; login limitado a 5 intentos/minuto por IP | [`backend/accounts/api/views.py`](backend/accounts/api/views.py) |
| DELETE archiva sin borrar historial y responde 204; PUT repetido no inserta filas; rechazos de avance quedan auditados | [`backend/tracking/services.py`](backend/tracking/services.py) |
| Rastreo limitado a 60 números/minuto por IP; muestra ubicaciones del catálogo cerrado y oculta valores antiguos no catalogados | [`backend/tracking/api/throttles.py`](backend/tracking/api/throttles.py), [`backend/tracking/api/serializers.py`](backend/tracking/api/serializers.py) |
| Configuración por variables de entorno, sin secretos en el repositorio | [`backend/config/settings.py`](backend/config/settings.py), [`backend/core/tests/test_settings.py`](backend/core/tests/test_settings.py) |
| Dependencias con versiones fijas | [`backend/requirements.txt`](backend/requirements.txt), [`backend/uv.lock`](backend/uv.lock) |
| Lint y 341 pruebas de backend en Linux (Python 3.10 y 3.12) y Windows; lint, typecheck, build y 362 pruebas de frontend | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |
| Web en React, TypeScript, Redux y Sass BEM: sitio público, rastreo real, acceso de personal y panel protegido | [`frontend/`](frontend/) |
| Todo en Docker: web, API, lectores, pruebas y herramientas | [`docker-compose.yml`](docker-compose.yml) |

## API de guías

La colección de Postman está en [`docs/postman/`](docs/postman/houndxpress.postman_collection.json). Su `baseUrl` es `http://127.0.0.1:8080`, la de Docker; sin Docker, cámbiala por `http://127.0.0.1:8000`.

Base: `/api/v1/`. Las operaciones de guías requieren sesión de personal activo
(`is_staff`). Para escribir, obtener `csrfToken` de `GET /api/v1/auth/csrf/` y
enviarlo en `X-CSRFToken`, conservando las cookies de sesión y CSRF.

| Método y ruta | Uso |
|---|---|
| `GET /guides/?search=Monterrey` | Busca por parte del número o del destino; sin búsqueda devuelve el listado normal. Cursor por fecha descendente, 20 resultados por defecto; `page_size` máximo 100. |
| `POST /guides/` | Alta con `trackingNumber`, `origin`, `destination`, `recipient` y `serviceLevel` opcional; responde 201 con la primera etapa. |
| `GET /guides/{number}/` y `GET /guides/{number}/history/` | Detalle e historial del personal. |
| `PUT /guides/{number}/` | Avanza con `stage` y `location` opcional. Solo acepta las ubicaciones exactas de [`ALLOWED_LOCATIONS`](backend/tracking/values.py); omitirla o enviar cadena vacía no agrega ubicación. |
| `DELETE /guides/{number}/` | Archiva sin borrar filas ni historial; responde 204 sin cuerpo. |
| `GET /guides/summary/` | Contadores de guías no archivadas. |
| `GET /public/track/?numbers=a,b` | Público, de 1 a 10 números; devuelve estado e historial mínimo con ubicación catalogada. Las ubicaciones antiguas fuera del catálogo quedan vacías en público, sin modificar los datos guardados. |
| `POST /auth/login/`, `POST /auth/logout/`, `GET /auth/me/` | Inicio con `username` y `password`, cierre de sesión y perfil; login también exige CSRF. |

Los errores incluyen `detail` y `code`: validación 400, acceso 403, recurso
inexistente 404, duplicado o transición inválida 409 y límite excedido 429. El PUT
de la etapa actual es idempotente. Los alias de compatibilidad se mantienen en
[`tracking/api/urls.py`](backend/tracking/api/urls.py).

En desarrollo, los orígenes de los proxies locales de React están permitidos por
`CSRF_TRUSTED_ORIGINS`. En producción, definir los orígenes HTTPS autorizados con
`DJANGO_CSRF_TRUSTED_ORIGINS`; no se habilitan orígenes arbitrarios.

## Inicio rápido

### Con Docker (recomendado)

Necesitas Git y Docker Desktop encendido. No se instala nada más en tu computadora y no hace falta un archivo `.env`.

```bash
git clone https://github.com/pipeTawns-x/Houndxpress.git
cd Houndxpress
docker compose up --build
```

Abre <http://localhost:8080/>. Ahí están la web, la API (`/api/v1/`), el admin (`/admin/`) y las páginas de estado (`/estado/<número>/`). Para detenerlo, `Ctrl+C`; los datos se conservan. `docker compose down --volumes` los borra.

En otra terminal, en la misma carpeta, carga las guías de ejemplo y crea las cuentas:

```bash
docker compose exec backend python manage.py loaddata demo_guides
docker compose exec backend python manage.py create_reviewer
```

El segundo comando imprime la contraseña de `revisor`, que entra al panel. Para los clientes `cliente.demo` y `cliente.demo2`, que ven *Mis envíos* y el asistente, elige una contraseña de 12 caracteres o más:

```bash
printf 'Contraseña para los clientes de ejemplo: '; read -rs HOUND_DEMO_PASSWORD; export HOUND_DEMO_PASSWORD
docker compose exec -e HOUND_DEMO_PASSWORD backend python manage.py create_demo_customer
```

Todas las cuentas entran por <http://localhost:8080/acceso>.

| Servicio | Qué hace | Cuándo se enciende |
|---|---|---|
| `frontend` | nginx con la web compilada; reenvía a Django la API, el admin y las páginas de estado | siempre |
| `backend` | Django. No publica ningún puerto y lee el código en solo lectura | siempre |
| `lectores` | Cada 30 minutos lee las páginas de estado propias y las esperas públicas de carga en la frontera (CBP) | siempre |
| `pruebas` | Pruebas de Django, ruff y uv | `docker compose run --rm pruebas` |
| `pantallas` | Vite con recarga en <http://localhost:5173/>, Jest y ESLint | `docker compose --profile pantallas up` |

Las pruebas, sin instalar Python ni Node:

```bash
docker compose run --rm pruebas
docker compose run --rm --no-deps pantallas npm test
```

Si el puerto 8080 está ocupado, usa otro: `HOUND_PUERTO=8090 docker compose up`. Si tienes Ollama encendido con `qwen3:4b`, el asistente lo usa para elegir cómo saluda; sin él contesta con reglas.

### Sin Docker

Necesitas Git y Python 3.10 o superior (recomendado: 3.12). No hace falta crear un archivo `.env`.

**Antes de empezar:** la primera línea de cada bloque falla con `Necesitas Python 3.10 o superior` si tu Python es anterior (en macOS, el `python3` del sistema suele ser 3.9). En ese caso instala Python 3.12 desde [python.org](https://www.python.org/downloads/) (en macOS también con `brew install python@3.12`) y usa `python3.12` en lugar de `python3` en el bloque (en Windows, `py -3.12` en lugar de `py`). Para crear el entorno escribe `python3.12 -m venv --clear .venv` (Windows: `py -3.12 -m venv --clear .venv`): `--clear` reemplaza un `.venv` que ya exista, y sin él el entorno conserva Python 3.9.

#### macOS y Linux

```bash
python3 -c "import sys; assert sys.version_info >= (3, 10), 'Necesitas Python 3.10 o superior'"
git clone https://github.com/pipeTawns-x/Houndxpress.git
cd Houndxpress/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

#### Windows (PowerShell o cmd)

```powershell
py -c "import sys; assert sys.version_info >= (3, 10), 'Necesitas Python 3.10 o superior'"
git clone https://github.com/pipeTawns-x/Houndxpress.git
cd Houndxpress\backend
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py runserver
```

No hace falta activar el entorno virtual: cada comando usa directamente el Python de `.venv`. Si `py` no existe, usa `python` en su lugar (en la primera línea y en `python -m venv .venv`).

Resultado esperado en cualquier sistema: la consola muestra `Starting development server at http://127.0.0.1:8000/`. La advertencia `WARNING: This is a development server` es normal en local. Abre <http://127.0.0.1:8000/> en el navegador: redirige a `/api/v1/health/`, donde la página de la API navegable de Django REST Framework muestra `"status": "ok"` y `"database": "ok"`. Detén el servidor con `Ctrl+C`.

## Verificar la instalación

Con el servidor encendido, abre otra terminal y ejecuta (en Windows, `curl.exe`):

```bash
curl http://127.0.0.1:8000/api/v1/health/
```

La respuesta esperada es `{"status":"ok","database":"ok"}`.

Pruebas y lint, desde `backend/` en cualquier terminal (usan el Python de `.venv`, sin activarlo):

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python manage.py test
.venv/bin/python -m ruff check .
```

En Windows, escribe `.venv\Scripts\python` en lugar de `.venv/bin/python`. Resultado esperado: `Ran 341 tests` seguido de `OK`, y luego `All checks passed!`.

Para revisar el panel y el admin, carga las guías de demostración y crea la cuenta local:

```bash
.venv/bin/python manage.py loaddata demo_guides
.venv/bin/python manage.py create_reviewer
```

El comando imprime el usuario `revisor` y una contraseña aleatoria que no se guarda en ningún archivo. Si la pierdes, córrelo de nuevo. Solo funciona con `DJANGO_DEBUG=true`, el valor por defecto en desarrollo. Entra en <http://127.0.0.1:8000/admin/>.

## La web

La web está en `frontend/`. En desarrollo usa el proxy de Vite hacia Django, así que primero levanta la API (ver *Inicio rápido*) y después:

```bash
cd frontend
npm ci
npm run dev
```

Abre <http://localhost:5173/>. Para entrar al panel, desde `backend/` carga los datos de ejemplo con `python manage.py loaddata demo_guides`, crea la cuenta con `python manage.py create_reviewer` y entra en <http://localhost:5173/acceso>.

Con Docker no hace falta nada de esto: ver [Inicio rápido](#con-docker-recomendado).

Verificación del frontend: `npm test` (362 pruebas), `npm run typecheck`, `npm run lint` y `npm run build`.

Las imágenes y el video son propios e ilustrativos: no son fotos reales de Hound Express. Su origen está en [`docs/imagenes-del-sitio.md`](docs/imagenes-del-sitio.md).

## Configuración

Todas las variables son opcionales en desarrollo: `DJANGO_DEBUG`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` y `DJANGO_ENV_FILE`. Para cambiar alguna, defínela en el entorno o en el archivo privado `backend/.env`, que git ignora. Las notas sobre cada variable van como comentarios dentro de ese mismo archivo.

| Variable | Valor por defecto | Obligatoria cuando |
|---|---|---|
| `DJANGO_DEBUG` | `true` | nunca |
| `DJANGO_SECRET_KEY` | clave de desarrollo marcada como insegura | `DJANGO_DEBUG=false` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | `DJANGO_DEBUG=false` |
| `DJANGO_ENV_FILE` | `backend/.env` | nunca |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | los puertos locales 5173 y 8080 | `DJANGO_DEBUG=false` y la web usa otro origen |
| `HOUND_PUERTO` | `8080` (solo con Docker Compose) | nunca |
| `HOUND_SQLITE_PATH` | `backend/db.sqlite3` | nunca |
| `HOUND_PROXY_COUNT` | `0`; con Docker Compose, `1` | hay un proxy delante |
| `HOUND_TRUST_PROXY_HTTPS` | `false` | un proxy termina HTTPS |
| `HOUND_TRACKING_ORIGIN` | `http://127.0.0.1:8000` en desarrollo | se usan los lectores en producción |
| `HOUND_MODEL_URL`, `HOUND_MODEL_NAME` | vacía (con Docker Compose, el Ollama de esta computadora) y `qwen3:4b` | nunca |
| `HOUND_DEMO_PASSWORD` | ninguno | se crean los clientes de ejemplo |

Con `DJANGO_DEBUG=false` el proyecto no arranca si falta alguna de las dos últimas, y rechaza claves que empiecen con `django-insecure`. `DJANGO_ENV_FILE` cambia la ruta del archivo de variables; apuntarla a un archivo que no existe hace que las pruebas ignoren el `.env` local. La base de datos es SQLite (`backend/db.sqlite3`, creada por `migrate`).

## Seguridad

- **Sesión por defecto:** todo endpoint exige sesión (`IsAuthenticated`), salvo `GET /api/v1/health/`. Una vista nueva hereda esa regla; abrirla al público es una decisión explícita.
- **Contraseñas:** mínimo de 12 caracteres y rechazo de contraseñas comunes (OWASP ASVS 5.0, sección 6.2).
- **Producción:** con `DJANGO_DEBUG=false` se exigen clave secreta y hosts permitidos, y se activan redirección a HTTPS, HSTS de un año y cookies seguras con prefijo `__Host-`. Con esos valores, `manage.py check --deploy` no reporta avisos.
- **Datos:** el historial de etapas es de solo inserción y la etapa de una guía solo avanza a la siguiente; ambas reglas se aplican en el modelo, y la base añade restricciones sobre el formato del número de guía y los valores de la etapa. El SQL directo salta las validaciones del modelo; cerrarlo con permisos por rol está previsto para la Fase 3.
- **Dependencias:** los plazos para corregir componentes vulnerables y las reglas de autorización vigentes están en [`SECURITY.md`](SECURITY.md).

## Diagramas

Los cuatro diagramas son interactivos (archivos HTML autónomos) y se generan con [Archify](https://github.com/tt-a1i/archify). Aquí se muestran sus vistas previas; el detalle, los patrones con `archivo:línea` y cómo regenerarlos están en [`docs/diagramas/`](docs/diagramas/README.md).

**Arquitectura** ([`arquitectura.html`](docs/diagramas/arquitectura.html))

![Arquitectura de Hound Express](docs/diagramas/img/arquitectura.png)

**Modelo de datos** ([`modelo-de-datos.html`](docs/diagramas/modelo-de-datos.html))

![Modelo de datos de Hound Express](docs/diagramas/img/modelo-de-datos.png)

**Ciclo de vida de una guía** ([`ciclo-de-vida-guia.html`](docs/diagramas/ciclo-de-vida-guia.html))

![Ciclo de vida de una guía](docs/diagramas/img/ciclo-de-vida-guia.png)

**Secuencia de consultas** ([`secuencia-consultas.html`](docs/diagramas/secuencia-consultas.html))

![Secuencia de consultas del frontend](docs/diagramas/img/secuencia-consultas.png)

## Estructura del repositorio

```text
Houndxpress/
├── .github/workflows/ci.yml   # Lint, pruebas y los comandos de este README en cada push
├── AGENTS.md, CLAUDE.md       # Contexto del proyecto para agentes de IA
├── SECURITY.md                # Plazos de corrección y reglas de autorización
├── docs/
│   ├── STACK_HOUND_EXPRESS.md # Decisiones técnicas y licencias de las dependencias
│   └── diagramas/             # Diagramas interactivos (HTML), sus fuentes y vistas previas
└── backend/                   # Proyecto Django: aquí vive manage.py
    ├── config/                # settings, urls, wsgi y asgi
    ├── accounts/              # Modelo de usuario del sistema y su departamento
    ├── core/                  # Plataforma: punto de salud /api/v1/health/
    ├── tracking/              # Dominio de guías: Guide, StatusHistory, admin y datos de demostración
    ├── requirements.txt       # Dependencias de ejecución con versiones fijas
    ├── requirements-dev.txt   # Lo anterior más herramientas de desarrollo (ruff)
    └── pyproject.toml         # Declaración de dependencias; uv.lock fija el árbol completo
```

## Ramas

| Rama | Rol |
|---|---|
| `main` | Versión integrada y más completa del producto. Solo recibe cambios por PR desde `pruebas`. |
| `pruebas` | Integración: la suite completa y el CI en verde antes de pasar a `main`. |
| `backend` | La API en Django: modelos, reglas de etapas y, después, los endpoints. |
| `frontend` | La aplicación en React: sitio público, rastreo y panel de operaciones. |

El flujo es `backend` y `frontend` → PR a `pruebas` → PR de `pruebas` a `main`.

## Contexto del negocio

Hound Express es una empresa de mensajería dedicada a la importación en comercio electrónico, con entregas a nivel local e internacional. Cada guía debe registrar su estatus en este orden, y cada etapa tiene un departamento responsable:

| Orden | Etapa | Responsable |
|---|---|---|
| 1 | Recepción de carga | Aduana |
| 2 | Vehículo cargado | Aduana |
| 3 | Vehículo liberado | Operaciones |
| 4 | Vehículo en camino | Seguridad |
| 5 | Carga entregada | KAM |

Problemas que reporta la empresa:

- "Las guías de carga no siguen el proceso en el orden adecuado, saltando pasos para luego ponerlos con fechas posteriores."
- "El porcentaje de error es que de 100 guías solo el 31% siguen el proceso como debe ser y el otro 69% no lo sigue."
- "Pérdidas de 200k pesos MXN por sobrecostos y errores."
- "Se presentan errores humanos por sobrecarga."
- "No tienen datos para analizar y realizar históricos."

## Decisiones técnicas

El detalle está en [`docs/STACK_HOUND_EXPRESS.md`](docs/STACK_HOUND_EXPRESS.md). En resumen: Django 5.2 LTS con Django REST Framework; proyecto local con `manage.py` en lugar de una plantilla Docker de terceros; SQLite por ahora; modelo de usuario propio desde el inicio; ninguna dependencia con licencia copyleft. Los archivos `requirements*.txt` se generan desde `backend/uv.lock` y no se editan a mano; los comandos están en ese documento.

## Derechos de uso

Es un rediseño no oficial: no es el sitio de Hound Express, y su nombre y logotipo pertenecen a la empresa.

Este repositorio no incluye una licencia de código abierto. El código se cederá a Hound Express y el aviso de licencia se agregará cuando se formalice esa cesión. Las licencias de las dependencias están en [`docs/STACK_HOUND_EXPRESS.md`](docs/STACK_HOUND_EXPRESS.md).

## Autor

Felipe ([@pipeTawns-x](https://github.com/pipeTawns-x)).
