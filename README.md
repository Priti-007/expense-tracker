# Expense Tracker

A personal expense tracker built in Python: a terminal app and REST API using SQLite, and a web dashboard using a hosted PostgreSQL database (Neon).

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

- Add, list, edit and delete expenses from the terminal, API or website
- User accounts on the website, so each user sees only their own expenses
- Passwords stored as salted scrypt hashes
- Account locks for 15 minutes after 5 wrong passwords
- Daily totals, category line chart and spending over time
- Weekly comparison message
- Expense table by date or by month and year
- Light and dark mode

## Tech Stack

Python 3.13, SQLite, PostgreSQL (Neon), FastAPI, Uvicorn, Streamlit, Altair, pandas

## Setup (Windows PowerShell)

```powershell
git clone https://github.com/Priti-007/expense-tracker.git
cd expense-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For the dashboard, create `.streamlit/secrets.toml` with your own PostgreSQL connection string:

```toml
DATABASE_URL = "your-connection-string"
```

## Run

| Part | Command |
|---|---|
| Terminal app | `python tracker.py` |
| API (docs at `/docs`) | `python -m uvicorn api:app --reload` |
| Dashboard | `python -m streamlit run dashboard.py` |

## Note

The terminal app and API keep their data in a local SQLite file, separate from the website's data.