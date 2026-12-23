# TeamBoard — B2B Knowledge Base API

[![CI](https://github.com/khushityaagi/TeamBoard---B2B-Knowledge-Base-API-Platform/actions/workflows/tests.yml/badge.svg)](https://github.com/khushityaagi/TeamBoard---B2B-Knowledge-Base-API-Platform/actions/workflows/tests.yml)

TeamBoard is a REST API that allows companies to search a shared technical knowledge base and lets platform administrators monitor API usage. It uses Django REST Framework, PostgreSQL, and JWT authentication.

This is a backend course project based on a provided starter implementation. I set up the Docker environment and PostgreSQL, tested the API endpoints and access controls, checked the saved query logs, and documented the setup.

## Features

- Company registration and login with JWT tokens.
- Automatic company profile and API key generation using Django signals.
- Case-insensitive search across knowledge base questions and answers.
- Transactional query logging, including searches with no results.
- Admin-only usage statistics and top five search terms.

**Stack:** Python 3.12, Django, Django REST Framework, SimpleJWT, PostgreSQL, Docker Compose, Gunicorn, Postman, GitHub Actions.

## Architecture

![TeamBoard request and database architecture](docs/architecture.png)

<details>
<summary>Database schema and query flow</summary>

![Database relationship diagram](docs/database.png)

Company has a one-to-one relationship with Django User and a one-to-many relationship with QueryLog. KBEntry is a shared catalog.

![Knowledge base query flow](docs/query-flow.png)

</details>

## API endpoints

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auth/register/` | Public |
| POST | `/api/auth/login/` | Public |
| POST | `/api/kb/query/` | JWT |
| GET | `/api/admin/usage-summary/` | JWT + admin role |
| GET | `/health/` | Public |

Protected endpoints use the `Authorization: Bearer <access>` header. The generated API key is returned during registration/login, but protected routes currently authenticate with JWT.

For example, send `{"search": "select_related"}` to `POST /api/kb/query/` with a valid JWT to retrieve matching entries. The response includes the search term, match count and results.

Import the [Postman collection](postman/TeamBoard.postman_collection.json) for request bodies, expected status codes and automated response checks.

## Getting started

### Prerequisites

- Git
- Docker with Compose
- Postman (optional for manual API testing)

Clone the repository and create a local environment file:

```bash
git clone https://github.com/khushityaagi/TeamBoard---B2B-Knowledge-Base-API-Platform.git
cd TeamBoard---B2B-Knowledge-Base-API-Platform
```

Copy `.env.example` to `.env` using `Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` in Bash.

Set your own `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `PGADMIN_EMAIL`, and `PGADMIN_PASSWORD`. Keep `.env` out of Git. If database port 5432 is unavailable, set `POSTGRES_PORT=55432` in `.env`.

Start the services and populate the knowledge base:

```bash
docker compose --profile app up -d --build
docker compose exec web python manage.py seed_kb
```

The backend container applies Django migrations during startup. The seed command adds 15 entries and can be run again safely.

Create a platform administrator:

```bash
docker compose exec web python manage.py createsuperuser --username platformadmin
docker compose exec web python manage.py make_admin platformadmin
```

The second command is necessary because API administration is based on `Company.role`, not Django's superuser flag.

| Service | Local URL |
|---|---|
| API health check | http://127.0.0.1:8000/health/ |
| Django admin | http://127.0.0.1:8000/admin/ |
| PGAdmin | http://localhost:5050 |

To connect PGAdmin to PostgreSQL, use host `db`, internal port `5432`, and the database name, username, and database password from `.env`.

To stop the containers without deleting the database volume:

```bash
docker compose --profile app down
```

## Testing

```bash
docker compose exec web python manage.py test
```

Local verification results:

| Test | Result |
|---|---|
| Django automated tests | 17 passed |
| Postman assertions | 16 passed |
| Assignment scenarios | All 11 passed, including database verification |

For the Postman run, import the collection, set the `adminPassword` collection variable locally to the platform admin password, then run all requests in order.

The tests cover registration, duplicate usernames, login, missing or invalid authentication, matching and empty search results, invalid search input, and admin authorization. GitHub Actions also runs the automated tests using PostgreSQL.

### Postman results

![Postman collection runner showing 16 passing assertions and zero failures](docs/postman-results-1.png)

The screenshot is from the local Postman collection run.

<details>
<summary>Additional Postman results and database verification</summary>

![Postman runner query and admin permission results](docs/postman-results-2.png)

To verify search logging, run this query in PGAdmin:

```sql
SELECT id, company_id, search_term, results_count, queried_at
FROM api_querylog
ORDER BY id DESC;
```

![PGAdmin query log records](docs/query-log-verification.png)

![PGAdmin table counts](docs/database-counts.png)

The screenshots show local test data: 3 company records, 15 knowledge base entries and 4 search logs.

</details>

## Deployment

The included Dockerfile applies migrations and starts Gunicorn on the configured `PORT`. For a hosted HTTPS environment, configure a fresh secret key, `DATABASE_URL` (or the PostgreSQL variables), `DJANGO_ALLOWED_HOSTS`, trusted CSRF origins, `DJANGO_SECURE=true`, `DJANGO_DEBUG=false` and the appropriate trusted-proxy count. Seed the knowledge base and create/promote an administrator on the hosted instance.

The project has been tested locally; it is not currently publicly deployed.

## Repository layout

```text
api/        # Models, views, serializers, permissions, signals and tests
config/     # Django settings and URLs
docs/       # Architecture diagrams and test evidence
postman/    # Exported API collection
.github/    # CI workflow
```

## Future improvements

- Token refresh and API key rotation.
- Shared rate limiting, pagination and PostgreSQL full-text search.
- OpenAPI documentation and a hosted deployment.
