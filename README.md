# DealFlow

DealFlow is a full-stack buyer's order management application for a small used car dealership. The goal is to reduce manual data entry when preparing buyer's orders while allowing the user to verify details before saving or exporting an order.

## Current status

Version 1 (MVP): registration, login, logout, protected routes, owner and employee roles, vehicle records, and buyer's order CRUD are implemented. The app also includes a VIN lookup, draft transaction calculations, search, and a printable preliminary buyer's order.

This is a school demo. Use fictional buyers and vehicle information, not real customer records or identity documents.

## Tech stack

- React, React Router and Vite
- Python and Flask
- PostgreSQL and SQLAlchemy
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
flask --app app init-db
python app.py
```

On Windows, activate with `.venv\Scripts\activate` instead.

The local API runs at `http://127.0.0.1:5555`. Without a database URL, Flask creates a local SQLite database for development.

### PostgreSQL

With PostgreSQL running, create a new database named `dealflow`. Copy `backend/.env.example` to `backend/.env` and set the connection URL for your PostgreSQL installation. From the backend folder, load it before creating the tables or starting Flask:

```sh
set -a
source .env
set +a
flask --app app init-db
python app.py
```

Do not commit the `.env` file. Only the example is tracked.

### Database models

| Model | Purpose |
| --- | --- |
| User | Owner and employee account records |
| Vehicle | VIN and vehicle details |
| Order | Buyer information, the order owner, vehicle, and basic transaction amounts |
| Document | References to the order's private attachments |

A user can have many orders, a vehicle can be related to multiple orders, and an order can have multiple document records. The document model is reserved for future private ID uploads.

If you created a database in an earlier phase, Flask's init-db command does not add the new order columns to existing tables. For the school demo, initialize a new development database instead of deleting existing data. For example, from the backend terminal run:

```sh
export DATABASE_URL=sqlite:///dealflow_mvp.db
flask --app app init-db
python app.py
```

Keep the same database URL when running the app or creating an owner account.

### Frontend

Open a second terminal in the project folder.

```sh
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite. Register an employee account or log in. To create an owner account from the backend terminal, run `flask --app app create-owner`. Registration always creates employees.

Flask generates an in-memory development secret if `SECRET_KEY` is absent, so restarting Flask logs users out. Set your own random secret in the local .env file for persistent sessions. Use HTTPS and COOKIE_SECURE=1 in a hosted environment.

## How to use

1. Register an employee account, or log in as an owner.
2. Add a vehicle by entering its VIN. Look up the year, make, model and trim through the NHTSA vPIC API, or enter the details manually. Confirm color, mileage and price yourself.
3. Create a buyer's order using a saved vehicle. Enter the buyer, optional trade-in, price, taxes and other fees.
4. Review the estimated balance and save the draft. Edit or delete it from the order list.
5. Open the order and select Print / Save PDF. Your browser's print dialog can save it as a PDF to share manually.

Employees can add and view shared vehicles and create, view, edit or delete their own drafts. Owners can manage all drafts and edit or delete shared vehicles. Vehicles used on orders cannot be deleted. Registration always assigns the employee role; ownership and roles are enforced in Flask, not just React.

Authentication uses Flask sessions, hashed passwords and CSRF tokens for requests that change data.

## API routes

| Method | Route | Description |
| --- | --- | --- |
| GET | /api/health | Checks if the backend is running |
| GET | /api/auth/session | Read current user and CSRF token |
| POST | /api/auth/register | Register an employee account |
| POST | /api/auth/login | Log in |
| POST | /api/auth/logout | Log out |
| GET | /api/vehicles | List shared vehicles |
| POST | /api/vehicles | Add a vehicle |
| GET | /api/vehicles/lookup/:vin | Check inventory or decode VIN |
| GET | /api/vehicles/:id | View a vehicle |
| PUT | /api/vehicles/:id | Edit vehicle (owner only) |
| DELETE | /api/vehicles/:id | Delete unused vehicle (owner only) |
| GET | /api/orders | List accessible buyer's orders |
| POST | /api/orders | Create a draft owned by the signed-in user |
| GET | /api/orders/:id | View an accessible order |
| PUT | /api/orders/:id | Edit an accessible draft |
| DELETE | /api/orders/:id | Delete an accessible draft |

## Testing

Run `python -m pytest` from the backend folder with the virtual environment activated.

Run `npm run build` from the frontend folder to check the production build.

## Known limitations and next steps

- ID scanning and private ID image storage are planned but not implemented. Buyer information is entered manually.
- VIN lookup requires an internet connection to NHTSA. The tests simulate both successful and unsuccessful responses. Manual entry is available when a VIN cannot be decoded.
- Taxes and fees must be entered manually. Calculations are estimates, not tax advice or loan approval.
- All orders are drafts. Printing produces a preliminary sample, not a binding sales contract. The browser saves the PDF; automated document delivery is not implemented.
- The dealership's existing website is not connected yet. Saved vehicle records are shared within this demo.
- The app is not deployed or ready for real customer data. Production access controls, private document storage, and deployment security need additional review.

No actual customer IDs or transaction records should be committed to GitHub.
