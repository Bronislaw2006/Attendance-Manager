from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import sqlite3
import csv
import io

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

DATABASE = 'attendance.db'

def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            total_lectures INTEGER NOT NULL,
            missed_lectures INTEGER NOT NULL
        )''')
        db.commit()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    if request.method == 'POST':
        subjects = request.form.getlist('subject')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        total_lectures = request.form.getlist('total_lectures')
        missed_lectures = request.form.getlist('missed_lectures')

        db = get_db()
        for i, subject in enumerate(subjects):
            if subject.strip():
                db.execute('INSERT INTO subjects (name, start_date, end_date, total_lectures, missed_lectures) VALUES (?, ?, ?, ?, ?)',
                           (subject, start_date, end_date, int(total_lectures[i]), int(missed_lectures[i])))
        db.commit()
        db.close()
        flash('Subjects added successfully!')
        return redirect(url_for('dashboard'))

    return render_template('setup.html')

@app.route('/edit_setup', methods=['GET', 'POST'])
def edit_setup():
    db = get_db()
    subjects = db.execute('SELECT * FROM subjects').fetchall()

    if request.method == 'POST':
        # Clear existing subjects
        db.execute('DELETE FROM subjects')

        subjects = request.form.getlist('subject')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        total_lectures = request.form.getlist('total_lectures')
        missed_lectures = request.form.getlist('missed_lectures')

        for i, subject in enumerate(subjects):
            if subject.strip():
                db.execute('INSERT INTO subjects (name, start_date, end_date, total_lectures, missed_lectures) VALUES (?, ?, ?, ?, ?)',
                           (subject, start_date, end_date, int(total_lectures[i]), int(missed_lectures[i])))
        db.commit()
        db.close()
        flash('Setup updated successfully!')
        return redirect(url_for('dashboard'))

    db.close()
    return render_template('edit_setup.html', subjects=subjects)

@app.route('/dashboard')
def dashboard():
    db = get_db()
    subjects = db.execute('SELECT * FROM subjects').fetchall()
    attendance_data = []

    total_attended = 0
    total_planned = 0

    for subject in subjects:
        attended = subject['total_lectures'] - subject['missed_lectures']
        percentage = (attended / subject['total_lectures']) * 100 if subject['total_lectures'] > 0 else 0
        attendance_data.append({
            'name': subject['name'],
            'attended': attended,
            'total': subject['total_lectures'],
            'missed': subject['missed_lectures'],
            'percentage': round(percentage, 2)
        })
        total_attended += attended
        total_planned += subject['total_lectures']

    # Sort by percentage descending
    attendance_data.sort(key=lambda x: x['percentage'], reverse=True)

    overall_percentage = (total_attended / total_planned) * 100 if total_planned > 0 else 0

    db.close()
    return render_template('dashboard.html', attendance_data=attendance_data, overall_percentage=round(overall_percentage, 2))

@app.route('/report')
def report():
    db = get_db()
    subjects = db.execute('SELECT * FROM subjects').fetchall()
    report_data = []

    for subject in subjects:
        attended = subject['total_lectures'] - subject['missed_lectures']
        percentage = (attended / subject['total_lectures']) * 100 if subject['total_lectures'] > 0 else 0
        report_data.append({
            'name': subject['name'],
            'total': subject['total_lectures'],
            'missed': subject['missed_lectures'],
            'attended': attended,
            'percentage': round(percentage, 2)
        })

    db.close()
    return render_template('report.html', report_data=report_data)

@app.route('/download_csv')
def download_csv():
    db = get_db()
    subjects = db.execute('SELECT * FROM subjects').fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Subject', 'Total Lectures', 'Missed Lectures', 'Attended Lectures', 'Attendance %'])

    for subject in subjects:
        attended = subject['total_lectures'] - subject['missed_lectures']
        percentage = (attended / subject['total_lectures']) * 100 if subject['total_lectures'] > 0 else 0
        writer.writerow([subject['name'], subject['total_lectures'], subject['missed_lectures'], attended, f"{percentage:.2f}%"])

    output.seek(0)
    db.close()
    return send_file(io.BytesIO(output.getvalue().encode('utf-8')), mimetype='text/csv', as_attachment=True, download_name='attendance_report.csv')

@app.route('/reset')
def reset():
    db = get_db()
    db.execute('DELETE FROM subjects')
    db.commit()
    db.close()
    flash('All data reset!')
    return redirect(url_for('home'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
