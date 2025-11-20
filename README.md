# Olympics_DB Streamlit UI

This Streamlit app provides a simple UI to interact with the `Olympics_DB` MySQL database. It implements trigger/procedure-like logic in Python so you can run insertions and reports without needing to place the database-level triggers/procedures.

Prereqs

- Python 3.10+ (or 3.8+)
- MySQL server running on your machine

Defaults
-- Host: 127.0.0.1
-- User: root
-- Password: Tevin987? (pre-filled in the sidebar; change as needed)
-- Database: Olympics_DB

Install

Open a PowerShell terminal in this folder and run these commands to install and start the app:

```powershell
python -m pip install -r .\requirements.txt
streamlit run app.py
```

Defaults and quick connect
-- The UI sidebar is prefilled to match your environment: Host `127.0.0.1`, User `root`, Password `Tevin987?`, Database `Olympics_DB`.

- The app will attempt to auto-connect on load using these defaults. If auto-connect fails you can edit the values in the sidebar and press the `Connect (manual)` button.

Usage

- Use the tabs to view tables, insert Result rows (the app updates `Medal_Summary` to mimic your trigger), bulk insert athletes via CSV, generate reports, and run small utilities like medal value and country rank.

Notes

- The full SQL with triggers/procedures is included in `create_db.sql` for reference. Some DELIMITER-style blocks were simplified; the Streamlit app implements key logic in Python.
- The app is meant for development and testing only. Back up your DB before running writes.
