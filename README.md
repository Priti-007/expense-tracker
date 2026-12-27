# Expense Tracker

A personal expense tracker built by hand in Python, with a terminal app and a REST API, storing data in SQLite.

## Features

- Add, list, edit and delete expenses
- Terminal menu and web API using the same database
- Input checks for dates and amounts
- Terminal app asks for confirmation before deleting

## Tech Stack

- Python 3.13
- SQLite
- FastAPI and Uvicorn

## Setup (Windows PowerShell)

```powershell
git clone https://github.com/Priti-007/expense-tracker.git
cd expense-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

Terminal app:

```powershell
python tracker.py
```

API:

```powershell
python -m uvicorn api:app --reload
```

Then open http://127.0.0.1:8000/docs

## API Endpoints

| Method | Path | Action |
|---|---|---|
| GET | `/expenses` | List expenses |
| POST | `/expenses` | Add an expense |
| PUT | `/expenses/{expense_id}` | Edit an expense |
| DELETE | `/expenses/{expense_id}` | Delete an expense |

## Project Structure

| File | Purpose |
|---|---|
| `database.py` | Creates and connects to the database |
| `tracker.py` | Terminal app |
| `api.py` | Web API |
| `requirements.txt` | Packages needed for the API |

## Roadmap

- [x] Phase 1: Terminal app with SQLite
- [x] Phase 2: Web API with FastAPI
- [ ] Phase 3: Streamlit charts and deployment