# DealFlow

DealFlow is a full-stack buyer's order management application for a small used car dealership. The goal is to reduce manual data entry when preparing buyer's orders while allowing the user to verify details before saving or exporting an order.

## Current status

Phase 1: project setup. The React frontend and Flask API are connected. The database, accounts, and order features will be added in separate phases.

## Tech stack

- React and Vite
- Python and Flask
- PostgreSQL and SQLAlchemy (planned in Phase 2)
- Git and GitHub

## Setup

Install Python 3 and Node.js (use Node 22.12 or later).

### Backend

Open a terminal in the project folder.

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows, activate with `.venv\Scripts\activate` instead.

The local API runs at `http://127.0.0.1:5555`.

### Frontend

Open a second terminal in the project folder.

```sh
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite. The page should show **Backend connected** when Flask is running.

## API routes

| Method | Route | Description |
| --- | --- | --- |
| GET | /api/health | Checks if the backend is running |

## Testing

Run `python -m pytest` from the backend folder with the virtual environment activated.

Run `npm run build` from the frontend folder to check the production build.

## Planned features

- Owner and employee login and permissions
- Buyer’s order CRUD and vehicle records
- VIN lookup and ID scanning
- Automatic transaction calculations and PDF export

The school project will use fictional customer data. No actual customer IDs or transaction records should be committed to GitHub.
