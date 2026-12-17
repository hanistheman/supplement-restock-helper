# AGENTS.md

## Project

Supplement Restock Tracker is a full-stack application with a Django REST Framework API and a React single-page frontend.

- `backend/`: Python, Django, Django REST Framework, Django ORM, PostgreSQL in deployment/local Docker; SQLite is used by default for local development and tests.
- `frontend/`: JavaScript (JSX), React, Vite, Tailwind CSS v4. This repository does not currently use TypeScript.
- CI is defined in `.github/workflows/ci.yml`. It checks the backend, migration state, PostgreSQL migrations, backend tests, and frontend production build.

## Repository map

- `backend/config/`: Django settings, URL routing, and WSGI configuration.
- `backend/tracker/`: models, serializers, authentication, API views, and Django migrations.
- `backend/logic.py`: supplement supply and restock calculations.
- `backend/tracker/services.py`: application services.
- `backend/tests/`: pytest tests for API, authentication, calculations, notifications, and rate limiting.
- `frontend/src/`: React app, API client, pages, and reusable components.
- `backend/README.md` and `frontend/README.md`: setup and component-specific details.

## Setup and commands

Run commands from the indicated directory. Use the lockfile and existing dependency manifests; do not introduce another package manager.

Backend, from `backend/`:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
python manage.py check
python manage.py makemigrations --check --dry-run
```

`requirements-dev.txt` includes the runtime requirements and pytest tooling. Tests use the in-memory SQLite settings in `config/test_settings.py`; they do not require PostgreSQL. For local API development, `python manage.py runserver` starts Django on `127.0.0.1:8000`. Use `python manage.py migrate` to apply migrations to the configured development database.

Frontend, from `frontend/`:

```bash
npm ci
npm run dev
npm run lint
npm run build
```

Vite serves the frontend at `http://localhost:5173` by default. `npm run lint` runs Oxlint. There are no frontend test or typecheck scripts currently defined in `frontend/package.json`.

## Implementation guidance

- Follow the surrounding code style: Python for backend code and JavaScript/JSX for frontend code. Do not convert files to TypeScript or add a new framework without a task requirement.
- Keep backend request handling in views, validation/representation in serializers, persistence in Django models, and reusable business logic in the existing logic/services modules.
- Reuse existing frontend components and API helpers. Keep API requests centralized in `frontend/src/api.js` where practical, and follow the existing React and Tailwind patterns.
- Preserve the existing REST routes, bearer-token behavior, and per-user data isolation unless the task explicitly changes them.
- Add or update focused tests when changing backend behavior. Keep tests in `backend/tests/` and use the existing pytest-django fixtures and isolated database configuration.
- For model/schema changes, create migrations with `python manage.py makemigrations`; never hand-edit generated migration files. Review generated migrations and test their behavior.
- Avoid adding dependencies when existing libraries suffice. If a dependency is needed, update the relevant manifest and lockfile using its existing package manager.

## Data, configuration, and security

- Never commit secrets, credentials, local databases, or `.env` files. Use `backend/.env.example` as the configuration reference and keep real values local.
- Never hardcode credentials or production secrets. Do not expose tokens, passwords, or private user data in logs or error responses.
- Treat migrations and database commands carefully. Do not run destructive database operations or apply schema changes to a production/shared database without explicit authorization.
- Do not edit generated output such as `frontend/dist/`, `frontend/node_modules/`, or Python cache files.
- Preserve backward compatibility for existing API clients where possible; coordinate intentional contract changes across backend and frontend.

## Working with this repository

- Inspect the relevant code and tests before making changes; make the smallest coherent change that satisfies the task.
- Do not assume commands from another project layout. Run package commands inside `frontend/` and Python/Django commands inside `backend/`.
- Do not install dependencies, run migrations against a shared database, or make external changes unless the task authorizes them. Local, reversible checks should use the project commands above.
- After changes, report what changed and which relevant checks were run. If a check was not run or could not run, state that plainly.
- Do not commit or push unless explicitly asked.
