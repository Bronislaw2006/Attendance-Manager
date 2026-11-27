from datetime import date
import csv
import io
import os
import sqlite3

from flask import Flask, flash, g, redirect, render_template, request, send_file, url_for

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DATABASE = os.path.join(BASE_DIR, 'attendance.db')

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['DATABASE'] = os.environ.get('ATTENDANCE_DB_PATH', DEFAULT_DATABASE)


def get_db():
    """Return a request-scoped SQLite connection."""
    if 'db' not in g:
        db_path = app.config['DATABASE']
        db_dir = os.path.dirname(os.path.abspath(db_path))
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    """Close the request-scoped SQLite connection on teardown."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    """Initialize the SQLite database schema if it does not already exist."""
    with app.app_context():
        db = get_db()
        db.execute(
            '''CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                total_lectures INTEGER NOT NULL,
                missed_lectures INTEGER NOT NULL
            )'''
        )
        db.commit()


def _parse_subjects_form(form):
    """Validate and parse subject attendance rows from form input.

    Returns a tuple of (rows, start_date, end_date, error_message).
    """
    start_date_raw = (form.get('start_date') or '').strip()
    end_date_raw = (form.get('end_date') or '').strip()

    if not start_date_raw or not end_date_raw:
        return [], start_date_raw, end_date_raw, 'Start date and end date are required.'

    try:
        start_dt = date.fromisoformat(start_date_raw)
        end_dt = date.fromisoformat(end_date_raw)
    except ValueError:
        return [], start_date_raw, end_date_raw, 'Invalid date format. Please use YYYY-MM-DD.'

    if end_dt < start_dt:
        return [], start_date_raw, end_date_raw, 'End date cannot be earlier than start date.'

    names = form.getlist('subject')
    totals = form.getlist('total_lectures')
    missed_list = form.getlist('missed_lectures')

    if not (len(names) == len(totals) == len(missed_list)):
        return [], start_date_raw, end_date_raw, 'Malformed subject submission. Please fill out all fields for each row.'

    parsed_rows = []
    for index, (raw_name, raw_total, raw_missed) in enumerate(zip(names, totals, missed_list), start=1):
        name = raw_name.strip()
        total_str = raw_total.strip()
        missed_str = raw_missed.strip()

        if not name and not total_str and not missed_str:
            continue

        if not name:
            return [], start_date_raw, end_date_raw, f'Row {index}: Subject name is required.'

        try:
            total = int(total_str)
            missed = int(missed_str)
        except ValueError:
            return [], start_date_raw, end_date_raw, f'"{name}": Total and missed lectures must be whole numbers.'

        if total < 1:
            return [], start_date_raw, end_date_raw, f'"{name}": Total lectures must be at least 1.'
        if missed < 0:
            return [], start_date_raw, end_date_raw, f'"{name}": Missed lectures cannot be negative.'
        if missed > total:
            return [], start_date_raw, end_date_raw, f'"{name}": Missed lectures ({missed}) cannot exceed total lectures ({total}).'

        parsed_rows.append({
            'name': name,
            'start_date': start_date_raw,
            'end_date': end_date_raw,
            'total_lectures': total,
            'missed_lectures': missed,
        })

    if not parsed_rows:
        return [], start_date_raw, end_date_raw, 'Please enter at least one valid subject.'

    return parsed_rows, start_date_raw, end_date_raw, None


def _build_attendance_metrics(subjects):
    """Compute per-subject and overall attendance statistics."""
    records = []
    total_attended = 0
    total_planned = 0

    for subject in subjects:
        total = subject['total_lectures']
        missed = subject['missed_lectures']
        attended = max(0, total - missed)
        percentage = (attended / total) * 100 if total > 0 else 0.0
        records.append({
            'name': subject['name'],
            'start_date': subject['start_date'],
            'end_date': subject['end_date'],
            'attended': attended,
            'total': total,
            'missed': missed,
            'percentage': round(percentage, 2),
        })
        total_attended += attended
        total_planned += total

    overall_percentage = round((total_attended / total_planned) * 100, 2) if total_planned > 0 else 0.0
    return records, overall_percentage


# Ensure database table exists even when launched via `flask run` or WSGI
init_db()


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/setup', methods=['GET', 'POST'])
def setup():
    if request.method == 'POST':
        rows, start_date_val, end_date_val, error = _parse_subjects_form(request.form)
        if error:
            flash(error, 'error')
            form_rows = [
                {
                    'name': n,
                    'total_lectures': t,
                    'missed_lectures': m,
                }
                for n, t, m in zip(
                    request.form.getlist('subject'),
                    request.form.getlist('total_lectures'),
                    request.form.getlist('missed_lectures'),
                )
            ]
            return render_template(
                'setup.html',
                start_date=start_date_val,
                end_date=end_date_val,
                form_rows=form_rows,
            ), 400

        db = get_db()
        for row in rows:
            db.execute(
                'INSERT INTO subjects (name, start_date, end_date, total_lectures, missed_lectures) VALUES (?, ?, ?, ?, ?)',
                (row['name'], row['start_date'], row['end_date'], row['total_lectures'], row['missed_lectures']),
            )
        db.commit()
        flash('Subjects added successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('setup.html', start_date='', end_date='', form_rows=[])


@app.route('/edit_setup', methods=['GET', 'POST'])
def edit_setup():
    db = get_db()

    if request.method == 'POST':
        rows, start_date_val, end_date_val, error = _parse_subjects_form(request.form)
        if error:
            flash(error, 'error')
            submitted_subjects = [
                {
                    'id': '',
                    'name': n,
                    'start_date': start_date_val,
                    'end_date': end_date_val,
                    'total_lectures': t,
                    'missed_lectures': m,
                }
                for n, t, m in zip(
                    request.form.getlist('subject'),
                    request.form.getlist('total_lectures'),
                    request.form.getlist('missed_lectures'),
                )
            ]
            return render_template('edit_setup.html', subjects=submitted_subjects), 400

        db.execute('DELETE FROM subjects')
        for row in rows:
            db.execute(
                'INSERT INTO subjects (name, start_date, end_date, total_lectures, missed_lectures) VALUES (?, ?, ?, ?, ?)',
                (row['name'], row['start_date'], row['end_date'], row['total_lectures'], row['missed_lectures']),
            )
        db.commit()
        flash('Setup updated successfully!', 'success')
        return redirect(url_for('dashboard'))

    subjects = db.execute('SELECT * FROM subjects').fetchall()
    return render_template('edit_setup.html', subjects=subjects)


@app.route('/dashboard')
def dashboard():
    db = get_db()
    subjects = db.execute('SELECT * FROM subjects').fetchall()
    attendance_data, overall_percentage = _build_attendance_metrics(subjects)

    # Sort by percentage descending
    attendance_data.sort(key=lambda x: x['percentage'], reverse=True)

    return render_template(
        'dashboard.html',
        attendance_data=attendance_data,
        overall_percentage=overall_percentage,
    )


@app.route('/report')
def report():
    db = get_db()
    subjects = db.execute('SELECT * FROM subjects').fetchall()
    report_data, _ = _build_attendance_metrics(subjects)
    return render_template('report.html', report_data=report_data)


@app.route('/download_csv')
def download_csv():
    db = get_db()
    subjects = db.execute('SELECT * FROM subjects').fetchall()
    report_data, _ = _build_attendance_metrics(subjects)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Subject', 'Start Date', 'End Date', 'Total Lectures', 'Missed Lectures', 'Attended Lectures', 'Attendance %'])

    for subject in report_data:
        writer.writerow([
            subject['name'],
            subject['start_date'],
            subject['end_date'],
            subject['total'],
            subject['missed'],
            subject['attended'],
            f"{subject['percentage']:.2f}%",
        ])

    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name='attendance_report.csv',
    )


@app.route('/reset', methods=['POST'])
def reset():
    db = get_db()
    db.execute('DELETE FROM subjects')
    db.commit()
    flash('All data reset!', 'success')
    return redirect(url_for('home'))


if __name__ == '__main__':
    init_db()
    debug_mode = os.environ.get('FLASK_DEBUG', 'false').lower() in ('1', 'true', 'yes')
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', '5000'))
    app.run(host=host, port=port, debug=debug_mode)
