# Django Issue Tracker

A lightweight, production-ready issue tracker built with Django, HTMX, and PostgreSQL. It provides server-rendered HTML views with progressive HTMX enhancements for filtering and inline status updates, alongside a JSON REST API.

## Features

- Create, view, edit, and delete issues through standard HTML forms and detail views.
- Track issue **status** (`open`, `in_progress`, `resolved`) and **priority** (`low`, `medium`, `high`).
- Search across issue titles and descriptions and filter by status and priority (individually or combined).
- Update issue status in place and filter lists without full-page reloads using HTMX, while preserving full non-JavaScript POST/GET fallbacks.
- Manage issues programmatically via JSON API endpoints under `/api/issues/`.
- Run with zero-config SQLite locally or PostgreSQL + Gunicorn + WhiteNoise via Docker Compose.

## Technology Stack

- **Backend:** Python 3.12, Django 5.2
- **Dynamic UI:** Server-rendered Django templates + HTMX 2.0.4 (progressive enhancement)
- **Database:** PostgreSQL 16 (Docker Compose) / SQLite 3 (local development default)
- **WSGI & Static Files:** Gunicorn 23 + WhiteNoise (`CompressedStaticFilesStorage`)
- **Containerization:** Docker & Docker Compose

## Project Architecture

```text
.
├── config/                 # Django project settings, root URL routing, WSGI entrypoint
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── issues/                 # Core issue-tracking Django application
│   ├── migrations/         # Database schema migrations
│   ├── static/issues/      # Application stylesheet
│   ├── templates/          # Base layout, page templates, and HTMX HTML partials
│   ├── api_urls.py         # JSON API URL patterns
│   ├── api_views.py        # JSON serialization, validation, and API handlers
│   ├── forms.py            # ModelForm definitions for HTML issue CRUD
│   ├── models.py           # Issue model with indexed status and priority fields
│   ├── urls.py             # HTML view URL patterns
│   └── views.py            # Server-rendered and HTMX-aware views
├── tests/                  # Automated unit and integration test suite
│   └── test_issues.py
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── manage.py
└── requirements.txt
```

## Prerequisites

- **Docker setup:** Docker Engine with Docker Compose v2 (`docker compose`)
- **Local setup:** Python 3.12+ and `pip`

## Docker Setup (Recommended)

1. *(Optional)* Copy `.env.example` to `.env` and customize `SECRET_KEY` and `DB_PASSWORD`:

   ```sh
   cp .env.example .env
   ```

   > If `.env` is omitted, `docker-compose.yml` falls back to local development defaults.

2. Build and start the PostgreSQL and Django containers:

   ```sh
   docker compose up --build
   ```

   The `web` service waits for `db` to pass its `pg_isready` healthcheck, runs `migrate` and `collectstatic`, and starts Gunicorn on port `8000`.

3. Open [http://localhost:8000](http://localhost:8000).

4. Stop the containers with `Ctrl+C` or `docker compose down` (database data persists in the `postgres_data` volume; pass `-v` to delete the volume).

## Local Installation

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Environment Variables

All supported environment variables are listed in `.env.example`:

| Variable | Default (Local) | Default (Compose) | Description |
| --- | --- | --- | --- |
| `SECRET_KEY` | `local-development-key-change-me` | `local-compose-key-change-me` | Django cryptographic signing key (set a strong random value in production) |
| `DEBUG` | `true` | `false` | Enables Django debug mode when set to `true` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | `localhost,127.0.0.1` | Comma-separated list of allowed hostnames |
| `DB_ENGINE` | `sqlite` | `postgres` | Database backend selector (`postgres` or `sqlite`) |
| `DB_NAME` | `issuetracker` | `issuetracker` | PostgreSQL database name |
| `DB_USER` | `issuetracker` | `issuetracker` | PostgreSQL username |
| `DB_PASSWORD` | `issuetracker` | `issuetracker` | PostgreSQL password |
| `DB_HOST` | `db` | `db` | PostgreSQL hostname |
| `DB_PORT` | `5432` | `5432` | PostgreSQL port |

## Database Configuration

`config/settings.py` switches backends via `DB_ENGINE`:

- **`sqlite` (default when `DB_ENGINE` is unset):** Uses `BASE_DIR / "db.sqlite3"` so local development works immediately with no external services.
- **`postgres` (`DB_ENGINE=postgres`):** Connects via `django.db.backends.postgresql` using `psycopg` (`CONN_MAX_AGE=60`) and the `DB_*` variables.

## Web Routes

| Method | Route | Description |
| --- | --- | --- |
| `GET` | `/` | Searchable and filterable issue list (returns partial HTML on `HX-Request: true`) |
| `GET`, `POST` | `/issues/new/` | Create a new issue |
| `GET` | `/issues/<id>/` | View issue details |
| `GET`, `POST` | `/issues/<id>/edit/` | Edit an existing issue |
| `POST` | `/issues/<id>/delete/` | Delete an issue |
| `POST` | `/issues/<id>/status/` | Update issue status (returns card fragment for HTMX or redirects otherwise) |

## JSON API

All endpoints under `/api/issues/` accept and return JSON. Validation errors return `400 Bad Request` with structured error details, unknown issue IDs return `404 Not Found`, and unsupported methods return `405 Method Not Allowed`.

| Method | Route | Description |
| --- | --- | --- |
| `GET` | `/api/issues/` | List all issues (`{"results": [...]}`) |
| `POST` | `/api/issues/` | Create an issue (`201 Created`) |
| `GET` | `/api/issues/<id>/` | Retrieve a single issue (`200 OK`) |
| `PATCH` | `/api/issues/<id>/` | Partially update supplied fields (`200 OK`) |
| `PUT` | `/api/issues/<id>/` | Update an issue (`title` required; omitted optional fields keep current values) |
| `DELETE` | `/api/issues/<id>/` | Delete an issue (`204 No Content`) |

### Issue Payload Fields

- `title` (`string`, required on `POST` and `PUT`, 1–200 non-whitespace characters)
- `description` (`string`, optional, defaults to `""`)
- `status` (`string`, one of `open`, `in_progress`, `resolved`, defaults to `open`)
- `priority` (`string`, one of `low`, `medium`, `high`, defaults to `medium`)

### Example Request

```sh
curl -X POST http://localhost:8000/api/issues/ \
  -H "Content-Type: application/json" \
  -d '{"title":"Investigate slow search","priority":"high"}'
```

## Running Tests & Checks

Run the automated test suite and verification checks inside your virtual environment:

```sh
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
python -m compileall -q config issues tests manage.py
docker compose config --quiet
```

The test suite in `tests/test_issues.py` covers HTML CRUD flows, form validation, search and filtering, HTMX partial responses and non-JS fallbacks, 404/405 error handling, and full JSON API CRUD and payload validation.

## Important Design Decisions

- **Progressive enhancement over SPA complexity:** Standard Django templates and form submissions handle all core workflows; HTMX enhances filtering and inline status updates by swapping targeted partials (`_issue_list.html` and `_issue_card.html`) without requiring a frontend build step.
- **Explicit JSON API validation:** `issues/api_views.py` validates JSON structure, allowed keys, field types, length bounds, and enum choices explicitly rather than silently ignoring unknown fields, returning clear `400` error payloads.
- **Zero-dependency static serving:** WhiteNoise (`CompressedStaticFilesStorage`) serves collected static assets directly through Gunicorn so the containerized app needs no separate Nginx reverse proxy for local/single-container deployment.
- **CSRF boundaries:** HTML views are protected by Django's `CsrfViewMiddleware`. JSON API endpoints are marked `@csrf_exempt` for stateless API clients; production deployments exposing public write access should layer authentication and permissions in front of these endpoints.
