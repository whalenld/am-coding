# Frontend (React) — OctoFit Tracker

This frontend was created with Create React App and consumes the Django REST API exposed by the backend.

Quick setup

1. Change to the frontend directory and install dependencies:

   cd octofit-tracker/frontend
   npm install

2. Environment

- For development the app expects REACT_APP_CODESPACE_NAME when running inside Codespaces so it can construct the correct dev API host. Example:

  REACT_APP_CODESPACE_NAME=<your-codespace-name> npm start

3. Start the app (development)

- Runs on port 3000 by default:

  npm start

Notes

- The frontend expects the backend API to be available on port 8000.
- When running in a Codespace, REACT_APP_CODESPACE_NAME helps construct the app URL used in fetch calls.
- The frontend components are in src/components/ — each is a simple functional React component that fetches lists from the API.

Ports used for development (do not change):
- 3000 (frontend)
- 8000 (backend)
- 27017 (MongoDB - private)

If you prefer, replace the repositorys existing frontend README with the contents of this file.
