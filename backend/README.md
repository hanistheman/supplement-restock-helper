# Supplement Tracker backend

Django REST Framework API using Django's ORM and migration system. The React client keeps using the existing routes and bearer token format.

## Start locally

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

The API listens on `http://127.0.0.1:8000`. PostgreSQL is available through `docker compose up -d`; configure `DATABASE_URL` to point to it. If `DATABASE_URL` is omitted, Django uses `backend/db.sqlite3`.

## Existing PostgreSQL database

The Django initial migration uses the existing `users`, `refresh_tokens`, `supplements`, and `sources` table names. For a database that already has those tables, back it up, review its schema, and run `python manage.py migrate --fake-initial` to record the initial migration. Apply remaining migrations with `python manage.py migrate`; existing skipped-day records are converted to each supplement's skipped-day count.

Create future schema changes with `python manage.py makemigrations` and apply them with `python manage.py migrate`.

## Tests and CI

Install the development dependencies and run the suite from `backend/`:

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests use Django's isolated test database. SQLite is the default when `DATABASE_URL` is not set, so local tests and GitHub Actions do not need a running PostgreSQL service. The workflow at `.github/workflows/backend-tests.yml` runs Django system checks, verifies migration files are current, and runs the full suite on pushes and pull requests that touch the backend.

## Configuration

Copy `.env.example` to `.env`. `SECRET_KEY` signs the 15-minute access tokens; refresh tokens are random, single-use values stored by SHA-256 hash for 30 days. Set `DJANGO_DEBUG=false` and a production secret before deployment. `NOTIFICATIONS_SECRET` protects the scheduled low-stock check. SMTP settings enable real mail; if `SMTP_HOST` is empty, notifications are printed to the server console.

## API

Auth endpoints: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, and `PATCH /auth/me/notifications`. Password recovery uses `POST /auth/password-reset/request` with `{ "email": "..." }`, followed by `POST /auth/password-reset` with `{ "token": "...", "password": "..." }`. Reset tokens expire after one hour and can be used once. A successful reset revokes all refresh tokens for that account. Reset requests return the same response whether or not the email is registered.

Supplement endpoints: `GET/POST /supplements`, `GET/PUT/DELETE /supplements/{id}`, `POST /supplements/{id}/restock`, `POST /supplements/{id}/adjustments`, `POST /supplements/{id}/sources`, `DELETE /sources/{id}`, plus scheduler-only `POST /notifications/run`.

Set `skipped_days_count` when creating or updating a supplement. It is a non-negative integer representing the number of days skipped and directly extends the projected supply by that many days. Restocking resets it to zero.

Add a cumulative serving adjustment with `POST /supplements/{id}/adjustments` and a JSON body such as `{ "amount": 1, "type": "extra_consumption" }`. The type can be `extra_consumption` or `skipped`; amounts must be positive. Extra servings are subtracted from the container's total doses before projection, while skipped servings are added. Both counters reset when the supplement is restocked and are returned as `extra_servings_count` and `skipped_servings_count`.

Login accepts the existing form-encoded `username`/`password` contract (email is used as username). Auth register/login are limited to five requests per minute per IP using Django's local memory cache; for multiple workers, configure a shared Django cache backend.
