# Customers API

[![CI](https://github.com/abrahamperz/customers-api/actions/workflows/ci.yml/badge.svg)](https://github.com/abrahamperz/customers-api/actions/workflows/ci.yml)

API REST para gestionar clientes, construida con **FastAPI**, **Pydantic v2**, **SQLAlchemy 2**, **Alembic** y **PostgreSQL**, empaquetada con **Docker**.

## Modelo

| Campo        | Tipo                | Notas                                         |
| ------------ | ------------------- | --------------------------------------------- |
| `id`         | `int`               | Autoincremental                               |
| `name`       | `str`               | 1–255 caracteres, se recortan espacios        |
| `email`      | `str`               | Formato validado, único, se guarda en minúsculas |
| `status`     | `ACTIVE \| PENDING \| BLOCKED` | Todo cliente nuevo nace en `PENDING`  |
| `created_at` | `datetime` (UTC)    | Asignado por el servidor                      |

## Endpoints

| Método  | Ruta                              | Éxito | Errores          |
| ------- | --------------------------------- | ----- | ---------------- |
| `GET`   | `/health`                         | 200   | —                |
| `POST`  | `/customers`                      | 201   | 409, 422         |
| `GET`   | `/customers?status=ACTIVE`        | 200   | 422              |
| `GET`   | `/customers/{customer_id}`        | 200   | 404, 422         |
| `PATCH` | `/customers/{customer_id}/status` | 200   | 404, 422         |

- **409 Conflict**: el email ya existe (comparación sin distinguir mayúsculas).
- **404 Not Found**: el cliente no existe.
- **422 Unprocessable Entity**: email con formato inválido, estado fuera de `ACTIVE/PENDING/BLOCKED`, campos faltantes o extra, `customer_id <= 0`.

Documentación interactiva: <http://localhost:8000/docs> (Swagger) y <http://localhost:8000/redoc>.

## Ejecución con Docker (recomendado)

Requisitos: Docker y Docker Compose.

```bash
docker compose up --build
```

Levanta PostgreSQL 16 y la API en <http://localhost:8000>. Al arrancar, el contenedor de la API corre `alembic upgrade head` antes de iniciar `uvicorn`, así que el esquema siempre queda en la última migración.

Para borrar también los datos: `docker compose down -v`.

## Ejecución local (sin Docker para la API)

Requisitos: Python 3.12+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env

docker compose up -d db      # o apuntá DATABASE_URL a tu propio PostgreSQL
alembic upgrade head
uvicorn app.main:app --reload
```

## Ejemplos de consumo

```bash
# Health check
curl http://localhost:8000/health
# {"status":"ok"}

# Crear cliente
curl -X POST http://localhost:8000/customers \
  -H "Content-Type: application/json" \
  -d '{"name": "Juan Pérez", "email": "juan@example.com"}'
# 201 {"id":1,"name":"Juan Pérez","email":"juan@example.com","status":"PENDING","created_at":"2026-11-27T19:37:35.745071Z"}

# Email duplicado
curl -X POST http://localhost:8000/customers \
  -H "Content-Type: application/json" \
  -d '{"name": "Juan", "email": "JUAN@example.com"}'
# 409 {"detail":"A customer with email 'juan@example.com' already exists"}

# Listar (opcionalmente filtrando por estado)
curl http://localhost:8000/customers
curl "http://localhost:8000/customers?status=ACTIVE"

# Obtener uno
curl http://localhost:8000/customers/1
curl http://localhost:8000/customers/99
# 404 {"detail":"Customer 99 not found"}

# Actualizar estado
curl -X PATCH http://localhost:8000/customers/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "ACTIVE"}'
# 200 {..., "status":"ACTIVE", ...}
```

## Migraciones (Alembic)

El historial vive en `alembic/versions/`. La URL de la base se toma de `DATABASE_URL`.

```bash
alembic upgrade head                              # aplicar
alembic downgrade -1                              # revertir la última
alembic revision --autogenerate -m "descripcion"  # nueva migración a partir de los modelos
alembic check                                     # falla si los modelos y las migraciones difieren
```

## Tests y calidad

```bash
pytest --cov=app                       # tests (SQLite en memoria, no requieren PostgreSQL)
ruff check .                           # lint
ruff format --check .                  # formato
mypy                                   # tipos (modo strict)
bandit -c pyproject.toml -r app alembic   # análisis de seguridad
```

Los tests cubren, entre otros: alta correcta con estado `PENDING`, email duplicado (incluso con distinta capitalización), email inválido, cliente inexistente (404), estado inválido (422), filtro por estado y la condición de carrera en el alta (violación del índice único traducida a 409).

## CI (GitHub Actions)

`.github/workflows/ci.yml` corre en cada push a `main` y en cada PR, con jobs en paralelo:

| Job          | Qué valida                                                                 |
| ------------ | -------------------------------------------------------------------------- |
| `lint`       | `ruff check`                                                               |
| `format`     | `ruff format --check`                                                      |
| `typecheck`  | `mypy` en modo strict (con plugin de Pydantic)                             |
| `security`   | `bandit`                                                                   |
| `test`       | `pytest` con cobertura mínima del 90 %                                     |
| `migrations` | `alembic upgrade head`, `alembic check` y downgrade/upgrade contra PostgreSQL real |
| `docker`     | que la imagen compile                                                      |

## Estructura

```
app/
├── main.py                  # create_app(): routers + manejadores de errores
├── api/
│   ├── deps.py              # inyección de sesión y servicio
│   ├── errors.py            # excepciones de dominio → respuestas HTTP
│   └── routes/              # endpoints (solo HTTP, sin lógica de negocio)
├── core/
│   ├── config.py            # settings vía variables de entorno
│   └── exceptions.py        # errores de dominio
├── db/                      # Base declarativa y sesión
├── models/                  # modelos SQLAlchemy
├── repositories/            # acceso a datos
├── schemas/                 # modelos Pydantic de entrada/salida
└── services/                # reglas de negocio
alembic/                     # migraciones
tests/
```

### Decisiones de diseño

- **Capas**: `routes → service → repository`. Los endpoints solo traducen HTTP; el servicio aplica las reglas (estado inicial `PENDING`, unicidad de email) y lanza excepciones de dominio que `api/errors.py` convierte en 404/409. Así el servicio se puede probar sin HTTP.
- **Unicidad de email**: se valida en el servicio para devolver un error claro y, además, la columna tiene índice único; si dos altas concurrentes pasan el chequeo, el `IntegrityError` también se traduce a 409.
- **Emails en minúsculas**: `Juan@Example.com` y `juan@example.com` se consideran el mismo cliente.
- **Estado como `VARCHAR` + `CHECK`** (no `ENUM` nativo de PostgreSQL): agregar un estado nuevo es una migración simple, sin `ALTER TYPE`.
- **`status` no se acepta en el alta** (`extra="forbid"`): un cliente siempre nace `PENDING` y solo cambia vía `PATCH /status`.
- **Tests sobre SQLite en memoria** para que sean rápidos y sin dependencias; la compatibilidad con PostgreSQL la cubre el job `migrations` del CI.
