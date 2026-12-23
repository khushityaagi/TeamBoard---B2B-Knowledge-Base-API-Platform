# TeamBoard: B2B Knowledge Base API

Django + Django REST framework + PostgreSQL, with JWT authentication.

## Endpoints

| Method | Path | Access | Success |
|---|---|---|---|
| POST | `/api/auth/register/` | Public | 201 |
| POST | `/api/auth/login/` | Public | 200 |
| POST | `/api/kb/query/` | JWT | 200 |
| GET | `/api/admin/usage-summary/` | JWT, `role = admin` | 200 |
| GET | `/health/` | Public | 200 |

Send the token as `Authorization: Bearer <access>`.

## Run locally

Needs Python 3.10+ and Docker.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

In `.env`, set `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD` and `PGADMIN_PASSWORD`.
`.env.example` has `DJANGO_DEBUG=true` for local work; keep it `false` in production.

### Database, migrations and seed data

```bash
docker compose up -d               # PostgreSQL and PGAdmin
python manage.py migrate
python manage.py seed_kb           # 15 entries, safe to re-run
python manage.py runserver
```

PGAdmin is at http://localhost:5050. Register a server with host `db`, port `5432`
and the `POSTGRES_*` values from `.env`. Tables: `api_company`, `api_kbentry`, `api_querylog`.

If port 5432 is already in use, change `POSTGRES_PORT` in `.env`.

### Create the platform admin

```bash
python manage.py createsuperuser   # username: platformadmin
python manage.py make_admin platformadmin
```

The first command also gives you the Django admin at `/admin/`. API access to the
usage summary depends only on `Company.role`, which the second command sets.

## Tests

```bash
python manage.py test
```

## Postman

1. Import `postman/TeamBoard.postman_collection.json`.
2. Create the platform admin (above) and set the `adminPassword` collection variable.
3. Run the whole collection in order.
4. Scenario 11: in PGAdmin run `SELECT * FROM api_querylog ORDER BY id DESC;`

## Deploy

The included `Dockerfile` runs migrations and starts Gunicorn on `$PORT`. Set:

| Variable | Value |
|---|---|
| `DJANGO_SECRET_KEY` | a new long random string |
| `DATABASE_URL` | your managed PostgreSQL URL (or the `POSTGRES_*` variables) |
| `DJANGO_ALLOWED_HOSTS` | your domain |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://your-domain` (for `/admin/`) |
| `DJANGO_SECURE` | `true` |
| `NUM_PROXIES` | usually `1` behind a platform load balancer |
| `DJANGO_DEBUG` | `false` |

Then run `seed_kb`, `createsuperuser` and `make_admin` once from the platform's shell.

To try the production container locally: `docker compose --profile app up --build`.

## Design notes

- **Signal and `_state.adding`:** Django clears this flag before `post_save` fires,
  so it is captured in `pre_save` and checked in `post_save` (`api/signals.py`).
- **Identity** always comes from the token (`request.user.company`), never the body.
- **`api_key`** is generated and returned as the brief requires, but requests are
  authenticated with the JWT. API-key authentication would be a natural next step.
- **Search** matches the whole phrase, case-insensitively, in question or answer.
- **Usage terms** are grouped exactly as typed, so `JWT` and `jwt` count separately.

## Before real customers

- Login throttling uses per-process memory; use a shared cache such as Redis for strict limits.
- There is no refresh-token endpoint; clients log in again when a token expires.
- `icontains` scans the table. For a large knowledge base, add PostgreSQL full-text or trigram search.
- The query endpoint returns every match and is not rate limited; consider pagination and quotas.
