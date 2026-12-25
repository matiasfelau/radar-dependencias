# Dependency Radar

[![CI](https://github.com/matiasfelau/radar-dependencias/actions/workflows/ci.yml/badge.svg)](https://github.com/matiasfelau/radar-dependencias/actions/workflows/ci.yml)

Registra las dependencias de tus proyectos, las compara con la base de vulnerabilidades [OSV](https://osv.dev) y avisa cuando aparece una nueva o hay una versión más reciente. Es una herramienta de análisis de composición de software (SCA) para Python y Node.js.

Lo desarrollé como trabajo práctico de Seguridad e Integridad de la Información (Ingeniería en Informática, UADE, 2026).

> **In English:** Software Composition Analysis tool for Python and Node.js projects. CI pipelines upload their `requirements.txt` or `package.json`; the service checks every dependency against OSV.dev on a schedule, tracks which vulnerabilities are active or resolved, and sends Telegram notifications. Built with FastAPI, PostgreSQL and React as a university project (UADE, Argentina, 2026).

![Pantalla de alertas con las dependencias de ejemplo](docs/alertas.png)

## Qué hace

- **Inventario** por proyecto y ambiente (Dev, Staging y Production), actualizado desde el pipeline con una clave por proyecto.
- **Escaneo** al registrar dependencias, cada 12 horas (configurable) y a pedido. Lo que OSV deja de informar pasa a resuelto; si OSV no responde, nada cambia de estado.
- **Alertas** con la severidad más alta de cada paquete y la última versión publicada en PyPI o npm.
- **Avisos por Telegram** de vulnerabilidades nuevas y actualizaciones disponibles, sin repetir los ya enviados.
- **Auto-monitoreo:** el radar escanea sus propias dependencias.
- **Usuarios** con contraseña temporal y administración desde la interfaz.

## Arquitectura

```mermaid
flowchart LR
    ci["Pipeline de CI/CD"]
    ui["Interfaz web<br/>React + TypeScript"]
    subgraph backend["Backend"]
        api["API<br/>FastAPI"]
        sched["Tarea programada<br/>APScheduler"]
        scan["Escáner"]
    end
    db[("PostgreSQL")]
    osv["OSV.dev"]
    reg["PyPI y npm"]
    tg["Telegram"]

    ci -- "requirements.txt o package.json" --> api
    ui --> api
    api --> scan
    sched --> scan
    api <--> db
    scan <--> db
    scan -- "vulnerabilidades" --> osv
    api -- "última versión" --> reg
    scan -- "avisos" --> tg
```

| Carpeta | Contenido |
|---|---|
| `backend/src/app/api` | Endpoints |
| `backend/src/app/parsers` | Lectura de `requirements.txt` y `package.json` |
| `backend/src/app/services` | Escaneo, consultas a OSV, PyPI y npm, avisos y usuarios |
| `backend/alembic` | Migraciones |
| `frontend/src` | Interfaz |
| `examples` | Archivos con versiones vulnerables para probar |

## Cómo levantarlo

Con Docker:

```bash
docker compose up --build -d
docker compose logs backend
```

En los logs aparece la contraseña temporal del usuario `admin`. La interfaz queda en http://localhost:5173 y pide cambiarla al entrar. La documentación de la API está en http://localhost:8000/docs.

Para probarlo:

1. En **Inventory**, creá un proyecto llamado `ejemplo` y copiá su API key.
2. Registrá uno de los archivos de ejemplo (en PowerShell, usá `curl.exe`):

   ```bash
   curl http://localhost:8000/api/v1/projects/register -H "X-API-Key: LA_CLAVE" -F project_name=ejemplo -F environment=Production -F dependency_file=@examples/requirements.txt
   ```

3. Actualizá la página: las vulnerabilidades están en **Alerts**.

Los avisos por Telegram son opcionales: el token del bot y el id del chat se cargan en **Settings** o en un `.env` copiado de `.env.example`.

## Uso desde un pipeline

Ejemplo con GitHub Actions, con la dirección del radar y la clave del proyecto guardadas como secretos:

```yaml
- name: Registrar dependencias
  run: |
    curl --fail-with-body "${{ secrets.RADAR_URL }}/api/v1/projects/register" \
      -H "X-API-Key: ${{ secrets.RADAR_API_KEY }}" \
      -F project_name=mi-app \
      -F environment=Production \
      -F dependency_file=@requirements.txt
```

## API

Todo cuelga de `/api/v1`. Salvo el registro de dependencias, el login y `health`, los endpoints piden `Authorization: Bearer <token>`.

| Endpoint | Qué hace |
|---|---|
| `POST /projects/register` | Registra las dependencias de un proyecto y las escanea (`X-API-Key`) |
| `GET /projects` · `POST /projects` | Lista el inventario · crea un proyecto y devuelve su clave |
| `POST /projects/{nombre}/api-key/rotate` · `DELETE /projects/{nombre}` | Cambia la clave · borra el proyecto |
| `GET /alerts/active` | Dependencias vulnerables o desactualizadas |
| `POST /alerts/debug/scan` · `GET /alerts/debug/vulnerabilities` | Escanea ahora · detalle por CVE (solo administradores) |
| `GET /settings` · `PUT /settings` · `POST /settings/test-telegram` | Intervalo de escaneo y Telegram |
| `/auth/*` · `/admin/users` | Sesión y contraseña · usuarios (solo administradores) |
| `GET /health` | Estado del servicio |

## Desarrollo

Con recarga en caliente:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up
```

Sin Docker para el backend y el frontend (Python 3.12, Node 22):

```bash
docker compose up -d postgres

cd backend
cp .env.example .env
pip install -e ".[dev]"
uvicorn app.main:app --reload

cd ../frontend
npm ci
npm run dev
```

Las migraciones se aplican al iniciar el backend. Estas son las comprobaciones que corre CI, además de levantar el compose:

```bash
cd backend && ruff check . && ruff format --check . && mypy src && pytest
cd frontend && npm run build
```

## Limitaciones

Es un proyecto académico, pensado para correr en local. Antes de exponerlo habría que resolver:

- **Permisos:** se guardan por usuario, pero la API solo distingue administradores.
- **Sesiones:** no vencen; terminan al cerrar sesión.
- **Contraseña temporal:** el cambio obligatorio lo exige la interfaz, no la API.
- **Secretos:** las claves de los proyectos y el token de Telegram se guardan sin cifrar, y cualquier usuario con sesión puede leer el token en `GET /settings`.
- **CORS:** acepta cualquier origen.

Y sobre los resultados:

- Analiza las dependencias declaradas, no las transitivas. De un rango como `^1.2.0` toma `1.2.0`, aunque se haya instalado otra.
- El indicador de exploit público sale de una lista fija de ejemplo, no de una fuente de inteligencia.
- La interfaz muestra la severidad más alta de cada paquete; el detalle por CVE llega por Telegram o por la API.
- Las vulnerabilidades se guardan por nombre y versión: si un paquete de PyPI y uno de npm coinciden en los dos, comparten las alertas.

## Licencia

[MIT](LICENSE)
