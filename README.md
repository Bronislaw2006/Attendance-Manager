# Attendance Manager

A lightweight, responsive web application built with **Flask** and **SQLite** that helps students track, visualize, and export their subject-wise lecture attendance.

---

## What This Project Does

Attendance Manager provides a simple workflow for monitoring academic attendance across a semester or custom date range:

1. **Configure Subjects & Term Dates** — Enter a start/end date along with one or more subjects, total planned/held lectures, and missed lectures.
2. **Track Attendance Visually** — View an interactive dashboard featuring an overall circular progress indicator and per-subject attendance cards sorted from highest to lowest percentage.
3. **Evaluate Standing at a Glance** — Each subject is automatically categorized into attendance tiers:
   - **Good:** `>= 75%` (Green)
   - **Average:** `50% – 74.99%` (Yellow)
   - **Poor:** `< 50%` (Red)
4. **Update, Export & Reset** — Edit your subjects at any time, inspect a tabular breakdown on the Report page, export your records to CSV, or wipe all data to start a new term.

---

## Features

- **Dynamic Subject Setup:** Add or remove multiple subject rows interactively before submitting.
- **Input Validation:** Client-side and server-side validation ensures dates are ordered (`end_date >= start_date`), lecture counts are valid whole numbers (`total_lectures >= 1`, `missed_lectures >= 0`), and missed lectures never exceed total lectures.
- **Visual Dashboard:** Circular SVG progress gauge for overall attendance plus color-coded progress bars per subject.
- **Detailed Reports & CSV Export:** Tabular summary with status badges and one-click `attendance_report.csv` download.
- **Dark / Light Mode:** Persistent theme switcher saved to `localStorage`.
- **Responsive UI:** Mobile-friendly navigation menu and adaptive layouts across desktop and mobile screens.
- **Zero-Config Persistence:** Automatically initializes a local SQLite database (`attendance.db`) regardless of the working directory you launch from.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend** | Python 3.10+, Flask |
| **Database** | SQLite (`sqlite3`) |
| **Templating** | Jinja2 |
| **Frontend Styling** | Tailwind CSS (CDN), Flowbite, Font Awesome, AOS |
| **Testing** | Pytest |

---

## Project Structure

```text
Attendance-Manager/
├── attendance_app/
│   ├── app.py                  # Flask application, routes, validation, DB helpers
│   └── templates/
│       ├── base.html           # Shared layout, navbar, theme toggle, flash alerts
│       ├── index.html          # Landing page and feature overview
│       ├── setup.html          # Initial subject & lecture setup form
│       ├── edit_setup.html     # Edit existing subjects and date range
│       ├── dashboard.html      # Overall & subject-wise attendance visualization
│       └── report.html         # Tabular attendance report & CSV export trigger
├── tests/
│   └── test_app.py             # Automated Pytest suite for routes, validation, CSV, reset
├── attendance.db               # SQLite database file (created/updated at runtime)
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git ignore rules
└── README.md                   # Project documentation
```

---

## Prerequisites

- **Python 3.10 or higher** (`python --version`)
- **pip** (Python package manager)
- Internet access when viewing the UI in a browser (for Tailwind CSS, Flowbite, Font Awesome, Google Fonts, and AOS CDN assets)

---

## Installation & Setup

1. **Navigate to the project folder:**

   ```bash
   cd Attendance-Manager
   ```

2. **Create and activate a virtual environment (recommended):**

   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **Windows (Command Prompt):**
     ```cmd
     python -m venv .venv
     .venv\Scripts\activate.bat
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

---

## How to Run the Application

### Option 1: Direct Python Execution (Recommended)

From the `Attendance-Manager` root directory:

```bash
python attendance_app/app.py
```

### Option 2: Using the Flask CLI

From the `Attendance-Manager` root directory:

```bash
flask --app attendance_app/app run
```

Once started, open your browser and visit:

```text
http://127.0.0.1:5000
```

### Optional Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `FLASK_HOST` | `127.0.0.1` | Host interface to bind (`python attendance_app/app.py`) |
| `FLASK_PORT` | `5000` | Port to listen on (`python attendance_app/app.py`) |
| `FLASK_DEBUG` | `false` | Set to `true` or `1` to enable Flask debug mode & auto-reloader |
| `SECRET_KEY` | `dev-secret-key-...` | Flask session secret key for flash messages |
| `ATTENDANCE_DB_PATH` | `<repo-root>/attendance.db` | Custom path for the SQLite database file |

Example (PowerShell with debug mode enabled):

```powershell
$env:FLASK_DEBUG = "true"
python attendance_app/app.py
```

---

## Usage Guide

1. **Home (`/`)** — Overview of the application with a **Get Started** button linking to Setup.
2. **Setup (`/setup`)** — Pick a **Start Date** and **End Date**, enter each **Subject Name**, **Total Lectures**, and **Missed Lectures**, use **Add Subject** to add more rows, then click **Calculate Attendance**.
3. **Dashboard (`/dashboard`)** — Inspect your overall attendance percentage and individual subject progress bars sorted from highest to lowest percentage.
4. **Edit Setup (`/edit_setup`)** — Modify existing subjects, lecture counts, or term dates, add new rows, or delete rows and click **Update Setup**.
5. **Report (`/report`)** — View a structured summary table with status badges and click **Download CSV** (`/download_csv`) to save `attendance_report.csv`.
6. **Reset Data** — Click **Reset Data** in the top navigation bar and confirm the prompt to clear all saved subjects.

---

## Routes Reference

| Method | Route | Description |
| --- | --- | --- |
| `GET` | `/` | Home landing page |
| `GET`, `POST` | `/setup` | Render setup form or validate & insert subjects |
| `GET`, `POST` | `/edit_setup` | Render edit form or validate & replace stored subjects |
| `GET` | `/dashboard` | Overall and per-subject attendance visualization |
| `GET` | `/report` | Tabular attendance report |
| `GET` | `/download_csv` | Export attendance data as `attendance_report.csv` |
| `POST` | `/reset` | Clear all records from the `subjects` table |

---

## Database Schema

The SQLite database contains a single `subjects` table:

```sql
CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    total_lectures INTEGER NOT NULL,
    missed_lectures INTEGER NOT NULL
);
```

---

## Running Tests

The project includes an automated test suite in `tests/test_app.py` using `pytest`.

1. Ensure `pytest` is installed in your environment:

   ```bash
   pip install pytest
   ```

2. Run the test suite from the `Attendance-Manager` root directory:

   ```bash
   pytest -v
   ```

---

## Troubleshooting

- **Missing styling or icons:** Templates load Tailwind CSS, Flowbite, Font Awesome, Google Fonts, and AOS from public CDNs. Make sure your browser has internet access.
- **Database location:** By default, `attendance.db` is created in the repository root (`Attendance-Manager/attendance.db`) regardless of which directory you execute `python` from. Override this anytime with `ATTENDANCE_DB_PATH`.
- **Port 5000 already in use:** Run on a different port with `FLASK_PORT=5001 python attendance_app/app.py` or `flask --app attendance_app/app run --port 5001`.

