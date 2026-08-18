# OctoFit Tracker

A simple fitness tracking demo app (Django REST + React) used for learning and local development.

This repository includes:
- backend/ — Django project using Djongo (MongoDB-compatible ORM)
- frontend/ — Create React App frontend consuming the REST API

Quick start (development):

1. Backend virtualenv and requirements
   - Create the Python venv:
     python3 -m venv octofit-tracker/backend/venv
   - Activate and install requirements:
     source octofit-tracker/backend/venv/bin/activate
     pip install -r octofit-tracker/backend/requirements.txt

2. Run backend (Django) on port 8000
   - Ensure MongoDB is running (default port 27017)
   - From repository root:
     python octofit-tracker/backend/manage.py migrate
     python octofit-tracker/backend/manage.py populate_db
     python octofit-tracker/backend/manage.py runserver 8000

3. Run frontend (React) on port 3000
   - In octofit-tracker/frontend/:
     npm install
     REACT_APP_CODESPACE_NAME=<your-codespace-name> npm start
   - Frontend expects REACT_APP_CODESPACE_NAME in dev to construct the API host when running in Codespaces.

Ports to forward for development (do not change):
- 8000 (backend)
- 3000 (frontend)
- 27017 (MongoDB, private)

Database seeding:
- A management command populate_db exists to insert example teams, users, activities, workouts and leaderboard entries:
  python octofit-tracker/backend/manage.py populate_db

Notes:
- The backend uses Djongo so MongoDB must be available during development.
- Use Django ORM and management commands rather than direct MongoDB scripts for schema/data.

Contributing:
- Update documentation with any breaking changes to run steps or environment variables.
- Keep README instructions aligned with the content in octofit-tracker/backend/ and octofit-tracker/frontend/.

License: MIT
