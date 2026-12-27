# Expense Tracker

A personal expense tracker built by hand in Python, with data stored in SQLite.

## Features

- Add, list, edit and delete expenses
- Input checks for dates and amounts
- Delete asks for confirmation
- Data is saved locally in a SQLite database

## Tech Stack

- Python 3.13
- SQLite (built into Python)

## How to Run

```powershell
git clone https://github.com/Priti-007/expense-tracker.git
cd expense-tracker
python tracker.py
```

No extra packages are needed.

## Project Structure

| File | Purpose |
|---|---|
| `database.py` | Creates and connects to the database |
| `tracker.py` | Menu and expense features |

## Roadmap

- [x] Phase 1: Terminal app with SQLite
- [ ] Phase 2: Web API with FastAPI
- [ ] Phase 3: Streamlit charts and deployment