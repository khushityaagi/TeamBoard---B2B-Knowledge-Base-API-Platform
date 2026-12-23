# TeamBoard — B2B Knowledge Base API Platform

[![CI tests](https://github.com/khushityaagi/TeamBoard---B2B-Knowledge-Base-API-Platform/actions/workflows/tests.yml/badge.svg)](https://github.com/khushityaagi/TeamBoard---B2B-Knowledge-Base-API-Platform/actions/workflows/tests.yml)

**A Dockerized Django REST API for company registration, shared technical knowledge search, and administrator-only usage analytics.**

TeamBoard enables companies to integrate a central knowledge base into their own tools. It authenticates clients using JWT, records every successful search (even when no entries match), and aggregates usage for administrators.

| Technology | Role |
|---|---|
| Python 3.12 · Django | Application runtime and ORM |
| Django REST Framework · SimpleJWT | REST endpoints, validation, authentication |
| PostgreSQL 16 | Persistent relational storage |
| Docker Compose · Gunicorn | Reproducible local application and database services |
| PGAdmin · Postman | Database inspection and API verification |
| GitHub Actions | Automated backend testing |

**Verification:** 17/17 Django tests passed; 16/16 Postman assertions passed; all 11 assignment scenarios verified, including the manual PostgreSQL check. Tested locally on 23–24 December 2026. No public cloud deployment is claimed.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Database design](#database-design)
- [API reference](#api-reference)
- [Run locally](#run-locally)
- [Testing and verification](#testing-and-verification)
- [Repository structure](#repository-structure)
- [Deployment configuration](#deployment-configuration)
- [Design decisions and limitations](#design-decisions-and-limitations)

## Features

- Company registration and login with secure password hashing and JWT access tokens.
- Automatic company profile creation and unique API-key generation via Django signals.
- Shared knowledge base seeded with 15 technical Q&A records across five categories.
- Case-insensitive keyword search across questions and answers using Django ORM Q objects.
- Atomic search and usage logging, including queries returning zero records.
- Role-based authorization for platform administrators.
- Usage summary with total requests, distinct querying companies and five most-searched terms.
- PostgreSQL-backed automated API tests, a reusable Postman collection, and CI workflow.

## Architecture

![TeamBoard backend architecture showing clients, DRF, public authentication, protected search and usage routes, PostgreSQL and PGAdmin](docs/architecture.png)

The registration and login endpoints are public. Other API routes require authentication by default, and the usage endpoint additionally checks the company's admin role.

## Database design

![Entity relationship diagram for Django User, Company, QueryLog and the shared KBEntry catalog](docs/database.png)

| Model | Fields and purpose |
|---|---|
| **Django User** | Built-in account record; stores username, email and hashed password. |
| **Company** | One-to-one with User; company name, unique API key, client/admin role and creation timestamp. |
| **KBEntry** | Shared technical question, answer, category and creation timestamp. |
| **QueryLog** | Many-to-one with Company; search term, result count and query timestamp. |

The Company profile is automatically created when a new User is saved. KBEntry is a shared catalog without a company foreign key. QueryLog identifies the authenticated caller.

### Knowledge base request lifecycle

![Flowchart showing JWT validation, company permission, search validation, atomic search and logging, and API response](docs/query-flow.png)

## API reference

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Authorization | Successful response |
|---|---|---|---|
| POST | `/api/auth/register/` | Public | 201 Created |
| POST | `/api/auth/login/` | Public | 200 OK |
| POST | `/api/kb/query/` | Bearer JWT | 200 OK |
| GET | `/api/admin/usage-summary/` | Bearer JWT + Company ADMIN role | 200 OK |
| GET | `/health/` | Public | 200 OK |

The four business endpoints correspond to the assignment. The health endpoint checks the database connection and application health.

### 1. Register a company

```json
{
  "username": "demo_company",
  "password": "Example-Only-Change-Me-123",
  "company_name": "Demo Company",
  "email": "developer@example.com"
}
```

Response shape (201):

```json
{
  "username": "demo_company",
  "company_name": "Demo Company",
  "api_key": "<generated-at-registration>",
  "access": "<jwt-access-token>"
}
```

Duplicate usernames return 400. A caller cannot choose its role or API key. The example password is a demonstration fixture; use a new password for an actual account.

### 2. Log in

Send username and password to `POST /api/auth/login/`.

```json
{
  "username": "demo_company",
  "password": "Example-Only-Change-Me-123"
}
```

A successful response includes `access`, `company_name`, and `api_key`. Invalid credentials return 401.

### 3. Search the knowledge base

Header: `Authorization: Bearer <access>`

```json
{
  "search": "select_related"
}
```

Example response using the seeded dataset:

```json
{
  "search": "select_related",
  "count": 2,
  "results": [
    {
      "id": "1",
      "question": "What is select_related in Django ORM?",
      "answer": "select_related performs a SQL JOIN and fetches related ForeignKey and OneToOne objects in the same query.",
      "category": "database"
    },
    {
      "id": "2",
      "question": "What is prefetch_related and how does it differ from select_related?",
      "answer": "prefetch_related runs a separate query per relation and joins in Python. It suits ManyToMany and reverse relations.",
      "category": "database"
    }
  ]
}
```

Actual record IDs depend on the database. A query with no matches returns 200 with `count: 0` and an empty `results` list. Invalid searches return 400; requests without valid JWT credentials return 401.

### 4. View administrator usage

Use the administrator's JWT with `GET /api/admin/usage-summary/`. A client account receives 403.

Example response based on a small local test dataset:

```json
{
  "total_queries": 4,
  "active_companies": 1,
  "top_search_terms": [
    {"search_term": "nothing-matches-this-xyz", "count": 2},
    {"search_term": "select_related", "count": 2}
  ]
}
```

The counts depend on the database contents. All successful searches are attributed to the company identified by the JWT, not a caller-provided company ID.

## Run locally

### Option A — Docker-only setup (verified)

Prerequisites: Git, Docker Desktop or a running Docker Engine with Compose, and Postman for manual testing. The web container uses Python 3.12, so the host does not need a separate Python installation.

```bash
git clone https://github.com/khushityaagi/TeamBoard---B2B-Knowledge-Base-API-Platform.git
cd TeamBoard---B2B-Knowledge-Base-API-Platform
```

Copy `.env.example` to `.env`.

```powershell
Copy-Item .env.example .env
```

On macOS/Linux, use `cp .env.example .env` instead. Set these values locally; never commit the resulting file:

| Variable | Value |
|---|---|
| `DJANGO_SECRET_KEY` | New long random secret |
| `POSTGRES_DB` | `teamboard` |
| `POSTGRES_USER` | `teamboard` |
| `POSTGRES_PASSWORD` | New strong database password |
| `POSTGRES_PORT` | `5432` (or `55432` if the host port is unavailable) |
| `PGADMIN_EMAIL` | Your local PGAdmin login email |
| `PGADMIN_PASSWORD` | New strong PGAdmin password |

Generate random values locally using a password manager or Python's `secrets.token_urlsafe()`. PGAdmin and PostgreSQL have separate passwords.

Start all services; the Dockerfile applies migrations automatically before starting Gunicorn.

```bash
docker compose --profile app up -d --build
docker compose exec web python manage.py seed_kb
docker compose exec web python manage.py createsuperuser --username platformadmin
docker compose exec web python manage.py make_admin platformadmin
```

The last command assigns the company-level admin role. Django's superuser flag by itself does not grant access to the usage-summary API.

| Local service | URL |
|---|---|
| Backend health check | http://127.0.0.1:8000/health/ |
| Django admin | http://127.0.0.1:8000/admin/ |
| PGAdmin | http://localhost:5050 |

To inspect PostgreSQL through PGAdmin, register a server with hostname `db`, **internal port 5432**, database `teamboard`, username `teamboard`, and the PostgreSQL password from `.env`. Even if the host port is changed, containers still communicate with the database through internal port 5432.

Stop the services without deleting the database volume using:

```bash
docker compose --profile app down
```

### Option B — Local Python environment

Use a compatible Python version (3.12 matches the Dockerfile and CI) and Docker for the database.

```bash
python -m venv .venv
# Activate it: Windows PowerShell .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d
python manage.py migrate
python manage.py seed_kb
python manage.py createsuperuser --username platformadmin
python manage.py make_admin platformadmin
python manage.py runserver
```

Create and populate `.env` before running these commands. Use the host database port and `POSTGRES_HOST=localhost` for the local-Python option.

## Testing and verification

The implementation was tested against a running PostgreSQL database.

| Verification | Observed result |
|---|---|
| Django automated test suite | 17 tests passed, 0 failures |
| Postman collection run | 11 requests, 16 assertions passed, 0 failures |
| Assignment acceptance scenarios | 11/11, including the manual database check |
| Knowledge base seed | 15 records |
| Live health endpoint | `{"status":"ok"}` |

### Automated backend tests

```bash
docker compose exec web python manage.py test
```

The suite covers signals, API key generation, repeated user saves, duplicate registration, password validation, login, no-token requests, case-insensitive search, answer search, no-match logging, invalid search handling, idempotent seed data, admin permissions and usage aggregation. GitHub Actions also runs the migration consistency check and tests against PostgreSQL.

### Postman acceptance tests

1. Import [TeamBoard Postman collection](postman/TeamBoard.postman_collection.json).
2. Create and promote the platform admin using the commands above.
3. Set `adminPassword` locally in the collection variables to your administrator password. The exported file intentionally leaves credentials blank.
4. Run the collection in order. The setup login retrieves the admin JWT, and the registration step generates a fresh test username.
5. Check QueryLog records in PGAdmin for both successful search scenarios.

| # | Scenario | Expected | Verified |
|---|---|---|---|
| 1 | Register company | 201 | Pass |
| 2 | Duplicate username | 400 | Pass |
| 3 | Login with valid credentials | 200 | Pass |
| 4 | Login with wrong password | 401 | Pass |
| 5 | Query without token | 401 | Pass |
| 6 | Query with matching results | 200, nonempty results | Pass |
| 7 | Query with no matches | 200, count 0 | Pass |
| 8 | Missing search field | 400 | Pass |
| 9 | Usage summary as CLIENT | 403 | Pass |
| 10 | Usage summary as ADMIN | 200, statistics | Pass |
| 11 | Verify both QueryLog entries in PGAdmin | Rows exist, correct counts | Pass |

<details open>
<summary>Postman collection runner — actual verification screenshots</summary>

![Postman runner summary showing 16 passed, zero failed, and authentication test results](docs/postman-results-1.png)

![Postman runner showing query and both client/admin authorization tests passing](docs/postman-results-2.png)

</details>

### PostgreSQL evidence

Run this read-only SQL in PGAdmin:

```sql
SELECT id, company_id, search_term, results_count, queried_at
FROM api_querylog
ORDER BY id DESC;
```

![Actual PostgreSQL query-log output with matching searches and zero-result searches](docs/query-log-verification.png)

The local database contained 3 company records, 15 knowledge base records and 4 query logs at the final verification. These were test records, not production customer metrics.

![Actual PGAdmin counts for the three required tables](docs/database-counts.png)

Screenshots are cropped from the genuine local test results; credentials and account UI are omitted.

## Repository structure

```text
.
├── .github/workflows/tests.yml
├── api/
│   ├── management/commands/  # seed_kb and make_admin
│   ├── migrations/
│   ├── tests/
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── permissions.py
│   ├── serializers.py
│   ├── signals.py
│   ├── urls.py
│   └── views.py
├── config/
│   ├── settings.py
│   └── urls.py
├── docs/                    # Architecture and real test evidence
├── postman/
│   └── TeamBoard.postman_collection.json
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── manage.py
├── README.md
└── requirements.txt
```

## Deployment configuration

The Dockerfile runs migrations and launches Gunicorn on the configured `PORT`. To configure deployment to an HTTPS-enabled environment, supply:

| Variable | Intended production value |
|---|---|
| `DJANGO_SECRET_KEY` | Fresh long random secret |
| `DATABASE_URL` | Managed PostgreSQL connection URL (or POSTGRES_* settings) |
| `DJANGO_ALLOWED_HOSTS` | Deployment hostname |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Trusted HTTPS origin for Django admin |
| `DJANGO_SECURE` | `true` when served behind correctly configured HTTPS |
| `NUM_PROXIES` | Number of trusted reverse proxies in the deployed topology |
| `DJANGO_DEBUG` | `false` |

Run `seed_kb`, `createsuperuser` and `make_admin` once in the deployment environment. Do not expose PGAdmin to the public internet. No hosted deployment has been verified; this repository is ready for local reproduction.

## Design decisions and limitations

- **Signals:** Django clears `instance._state.adding` before `post_save` fires. The implementation captures the flag in `pre_save`, then uses it in `post_save` to create the company profile and API key once.
- **Credential identity:** The API uses `request.user.company` from JWT authentication, rather than trusting a user-specified company ID.
- **Role-based authorization:** The custom admin permission checks `Company.role`, independently of Django's staff and superuser flags.
- **Atomic usage:** Search results and the associated query log are created within one database transaction.
- **API key vs. JWT:** The API key is generated and returned according to the brief. It is not an authentication method for the protected routes in this implementation.
- **Search and analytics:** Searches use whole-term, case-insensitive substring matching. Usage groups retain the supplied search terms; differently capitalized terms may be counted separately.

### Future work (not implemented)

- JWT refresh/revocation and API-key rotation with secure key storage.
- Shared Redis-backed rate limiting and caching, with company-level quotas.
- PostgreSQL full-text or trigram search, pagination and performance benchmarks.
- OpenAPI documentation, dashboard UI, stronger monitoring and public deployment.

This is a tested backend assignment and portfolio foundation, not a claim of production readiness.
