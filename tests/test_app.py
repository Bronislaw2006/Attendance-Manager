import csv
import io
import os
import sys

import pytest

# Allow importing attendance_app/app.py regardless of current working directory
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(PROJECT_ROOT, 'attendance_app')
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import app as attendance_module  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    """Provide a Flask test client backed by an isolated temporary SQLite database."""
    db_file = tmp_path / 'test_attendance.db'
    attendance_module.app.config.update(
        TESTING=True,
        DATABASE=str(db_file),
    )
    attendance_module.init_db()
    with attendance_module.app.test_client() as test_client:
        yield test_client


def test_home_and_empty_states(client):
    home_resp = client.get('/')
    assert home_resp.status_code == 200
    assert b'Track Your Attendance Effortlessly' in home_resp.data

    dash_resp = client.get('/dashboard')
    assert dash_resp.status_code == 200
    assert b'No Data Available' in dash_resp.data
    assert b'0.0%' in dash_resp.data or b'0%' in dash_resp.data

    report_resp = client.get('/report')
    assert report_resp.status_code == 200
    assert b'No Data Available' in report_resp.data
    assert b'<table' not in report_resp.data


def test_setup_dashboard_sorting_and_report(client):
    resp = client.post(
        '/setup',
        data={
            'start_date': '2026-01-10',
            'end_date': '2026-05-10',
            'subject': ['Physics', 'Mathematics', 'Chemistry'],
            'total_lectures': ['20', '25', '10'],
            'missed_lectures': ['10', '2', '1'],
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b'Subjects added successfully!' in resp.data

    # Mathematics: 23/25 = 92.0%, Chemistry: 9/10 = 90.0%, Physics: 10/20 = 50.0%
    # Overall: (23 + 9 + 10) / (25 + 10 + 20) = 42 / 55 = 76.36%
    body = resp.data.decode('utf-8')
    assert '76.36%' in body
    assert body.index('Mathematics') < body.index('Chemistry') < body.index('Physics')

    report_resp = client.get('/report')
    assert report_resp.status_code == 200
    report_body = report_resp.data.decode('utf-8')
    assert 'Good' in report_body
    assert 'Average' in report_body


def test_setup_validation_rejects_invalid_inputs(client):
    # Missed lectures exceeding total lectures
    resp = client.post(
        '/setup',
        data={
            'start_date': '2026-01-10',
            'end_date': '2026-05-10',
            'subject': ['Biology'],
            'total_lectures': ['10'],
            'missed_lectures': ['12'],
        },
    )
    assert resp.status_code == 400
    assert b'cannot exceed total lectures' in resp.data

    # End date earlier than start date
    resp_dates = client.post(
        '/setup',
        data={
            'start_date': '2026-05-10',
            'end_date': '2026-01-10',
            'subject': ['Biology'],
            'total_lectures': ['10'],
            'missed_lectures': ['1'],
        },
    )
    assert resp_dates.status_code == 400
    assert b'End date cannot be earlier than start date' in resp_dates.data

    # Non-numeric lecture counts
    resp_nan = client.post(
        '/setup',
        data={
            'start_date': '2026-01-10',
            'end_date': '2026-05-10',
            'subject': ['Biology'],
            'total_lectures': [''],
            'missed_lectures': ['0'],
        },
    )
    assert resp_nan.status_code == 400
    assert b'must be whole numbers' in resp_nan.data


def test_edit_setup_preserves_existing_data_on_invalid_submit(client):
    client.post(
        '/setup',
        data={
            'start_date': '2026-01-10',
            'end_date': '2026-05-10',
            'subject': ['History'],
            'total_lectures': ['20'],
            'missed_lectures': ['2'],
        },
    )

    invalid_edit = client.post(
        '/edit_setup',
        data={
            'start_date': '2026-01-10',
            'end_date': '2026-05-10',
            'subject': ['History'],
            'total_lectures': ['10'],
            'missed_lectures': ['15'],
        },
    )
    assert invalid_edit.status_code == 400

    # Existing record must still be intact
    dash_resp = client.get('/dashboard')
    assert b'History' in dash_resp.data
    assert b'90.0%' in dash_resp.data

    # Valid edit replaces existing subjects
    valid_edit = client.post(
        '/edit_setup',
        data={
            'start_date': '2026-01-10',
            'end_date': '2026-05-10',
            'subject': ['World History'],
            'total_lectures': ['20'],
            'missed_lectures': ['5'],
        },
        follow_redirects=True,
    )
    assert valid_edit.status_code == 200
    assert b'Setup updated successfully!' in valid_edit.data
    assert b'World History' in valid_edit.data
    assert b'75.0%' in valid_edit.data


def test_csv_download_and_reset(client):
    client.post(
        '/setup',
        data={
            'start_date': '2026-02-01',
            'end_date': '2026-06-01',
            'subject': ['Algorithms'],
            'total_lectures': ['40'],
            'missed_lectures': ['4'],
        },
    )

    csv_resp = client.get('/download_csv')
    assert csv_resp.status_code == 200
    assert csv_resp.mimetype == 'text/csv'
    rows = list(csv.reader(io.StringIO(csv_resp.data.decode('utf-8'))))
    assert rows[0] == ['Subject', 'Start Date', 'End Date', 'Total Lectures', 'Missed Lectures', 'Attended Lectures', 'Attendance %']
    assert rows[1] == ['Algorithms', '2026-02-01', '2026-06-01', '40', '4', '36', '90.00%']

    # GET /reset should not wipe data
    get_reset = client.get('/reset')
    assert get_reset.status_code == 405

    # POST /reset clears data
    post_reset = client.post('/reset', follow_redirects=True)
    assert post_reset.status_code == 200
    assert b'All data reset!' in post_reset.data

    dash_after = client.get('/dashboard')
    assert b'No Data Available' in dash_after.data

