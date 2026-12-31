# Expense Tracker

A personal expense tracker built in Python with SQLite: a terminal app, a REST API and a web dashboard.

**Live demo:** https://expense-tracker-priti.streamlit.app/

## Screenshots

### Add an expense
![Add expense](screenshots/Add%20Expense.png)

### Spending by category
![Category chart](screenshots/Category%20Chart.png)

### Spending over time
![Periodic expense chart](screenshots/Periodic%20Expense%20Chart.png)

### Monthly expense table
![Monthly expense table](screenshots/Total%20Expense%20of%20a%20month%20table.png)

## Features

- Terminal app and REST API: add, list, edit and delete expenses
- Web dashboard with user accounts, so each user sees only their own expenses
- Daily totals, category line chart and spending over time
- Weekly comparison message
- Expense table by date or by month and year
- Light and dark mode

## Tech Stack

Python 3.13, SQLite, FastAPI, Uvicorn, Streamlit, Altair, pandas

## Setup (Windows PowerShell)

```powershell
git clone https://github.com/Priti-007/expense-tracker.git
cd expense-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

| Part | Command |
|---|---|
| Terminal app | `python tracker.py` |
| API (docs at `/docs`) | `python -m uvicorn api:app --reload` |
| Dashboard | `python -m streamlit run dashboard.py` |

## Notes

- The dashboard stores its data separately from the terminal app and API.
- The live demo is for trying out the app. Its data can be erased when the app restarts.