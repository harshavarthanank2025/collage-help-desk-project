# College Helpdesk

A Flask and SQLite web application for students to report campus issues, staff to handle assigned tickets, and admins to manage accounts, categories, assignments, and ticket status.

## Features

- Student registration and sign-in with hashed passwords.
- Student ticket submission, ticket history, comments, and status tracking.
- Admin creation and activation/deactivation of student and staff accounts.
- Admin ticket assignment, status management, and category management.
- Staff views limited to their assigned tickets, with status updates and comments.
- CSRF protection for form submissions, parameterized SQL, and session version checks.

## Run locally in WSL

From the repository root:

```bash
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
if [ ! -f .env ]; then cp backend/.env.example .env; fi
```

Edit `.env` and set `SECRET_KEY` to a private random value. Keep `.env` and the SQLite database out of Git. Initialize the database and create the first administrator once:

```bash
python -m flask --app backend.app init-db
python -m flask --app backend.app create-admin
```

Start the local development server:

```bash
python -m flask --app backend.app run
```

Open `http://127.0.0.1:5000`. Students can create accounts using **Create an account**. Admins create staff accounts from **Users** and assign tickets from **Manage tickets**. Staff can update tickets after an admin assigns them.

## Main pages

- `/login` and `/register` — sign in and student registration
- `/student/dashboard`, `/tickets/new`, `/student/tickets` — student pages
- `/staff/dashboard` and `/staff/tickets` — staff pages
- `/admin/dashboard`, `/admin/tickets`, `/admin/categories`, `/admin/users` — admin pages
- `/healthz` — basic health response

## Project structure

- `backend/` — Flask application, routes, database schema, middleware, configuration, and utilities
- `frontend/templates/` — Jinja HTML templates organized by role
- `frontend/static/` — CSS, JavaScript, and image assets
- `instance/helpdesk.sqlite3` — local database (ignored by Git)

This is a local college project using Flask’s development server. For an HTTPS deployment, set `SESSION_COOKIE_SECURE=true` and use a production WSGI server with environment-specific security configuration. Student registration does not verify email ownership.
