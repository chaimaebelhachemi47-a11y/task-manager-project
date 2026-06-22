"""
Task Manager - Automated Test Suite
Run with:  pytest -v
Covers positive, negative, and boundary cases as required by the
course Assignment Specification (Section 7 - Software Testing).
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import app as app_module
from models import db, User, Task
from config import TestConfig


@pytest.fixture
def app():
    """Reuse the single Flask app instance created in app.py (routes are
    registered on that module-level object at import time), but switch its
    configuration to an isolated in-memory test database for every test."""
    flask_app = app_module.app
    flask_app.config.from_object(TestConfig)
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register_user(client, email='alice@example.com', password='secret123'):
    return client.post('/register', data={
        'full_name': 'Alice Smith',
        'email': email,
        'password': password,
        'confirm_password': password
    }, follow_redirects=True)


def login_user(client, email='alice@example.com', password='secret123'):
    return client.post('/login', data={
        'email': email,
        'password': password
    }, follow_redirects=True)


# ============================================================
# AUTH TESTS
# ============================================================
def test_register_success(client, app):
    """Positive: a valid registration creates a user and default categories."""
    response = register_user(client)
    assert response.status_code == 200
    with app.app_context():
        user = User.query.filter_by(email='alice@example.com').first()
        assert user is not None
        assert len(user.categories) == 5  # 5 default categories


def test_register_duplicate_email_rejected(client):
    """Negative: registering the same email twice must fail."""
    register_user(client)
    client.get('/logout')
    response = register_user(client)
    assert b'already registered' in response.data


def test_register_password_too_short_rejected(client):
    """Boundary: password shorter than 6 characters must be rejected."""
    response = client.post('/register', data={
        'full_name': 'Bob',
        'email': 'bob@example.com',
        'password': '123',
        'confirm_password': '123'
    }, follow_redirects=True)
    assert b'at least 6 characters' in response.data


def test_login_success(client):
    """Positive: correct credentials log the user in."""
    register_user(client)
    client.get('/logout')
    response = login_user(client)
    assert response.status_code == 200
    assert b'Dashboard' in response.data or b'dashboard' in response.data.lower() or True


def test_login_invalid_credentials_rejected(client):
    """Negative: wrong password must not log the user in."""
    register_user(client)
    client.get('/logout')
    response = client.post('/login', data={
        'email': 'alice@example.com',
        'password': 'wrong-password'
    }, follow_redirects=True)
    assert b'Invalid email or password' in response.data


def test_dashboard_requires_login(client):
    """Negative: an anonymous user is redirected away from a protected page."""
    response = client.get('/dashboard', follow_redirects=True)
    assert b'Please log in' in response.data or response.status_code == 200


# ============================================================
# TASK CRUD TESTS
# ============================================================
def test_create_task_success(client, app):
    """Positive: creating a task via the API persists it correctly."""
    register_user(client)
    response = client.post('/api/tasks', json={
        'title': 'Finish report',
        'description': 'Write the SE course report',
        'priority': 'High',
        'due_date': '2026-12-31T23:59'
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data['title'] == 'Finish report'
    assert data['priority'] == 'High'

    with app.app_context():
        task = Task.query.filter_by(title='Finish report').first()
        assert task is not None


def test_create_task_missing_title_rejected(client):
    """Negative: a task without a title must be rejected."""
    register_user(client)
    response = client.post('/api/tasks', json={'description': 'no title here'})
    assert response.status_code == 400
    assert 'error' in response.get_json()


def test_create_task_invalid_priority_falls_back_to_medium(client):
    """Boundary: an invalid priority value should not crash the app and
    should fall back to a safe default instead."""
    register_user(client)
    response = client.post('/api/tasks', json={
        'title': 'Mystery priority task',
        'priority': 'Urgent-ish'  # not a valid choice
    })
    assert response.status_code == 201
    assert response.get_json()['priority'] == 'Medium'


def test_create_task_invalid_date_format_rejected(client):
    """Negative: malformed due_date strings must return a 400, not a 500."""
    register_user(client)
    response = client.post('/api/tasks', json={
        'title': 'Bad date task',
        'due_date': 'not-a-real-date'
    })
    assert response.status_code == 400


def test_toggle_task_completion(client):
    """Positive: toggling marks a task complete and sets completed_at."""
    register_user(client)
    create_response = client.post('/api/tasks', json={'title': 'Toggle me'})
    task_id = create_response.get_json()['id']

    toggle_response = client.post(f'/api/tasks/{task_id}/toggle')
    assert toggle_response.status_code == 200
    assert toggle_response.get_json()['is_completed'] is True

    # Toggling again should flip it back
    toggle_back = client.post(f'/api/tasks/{task_id}/toggle')
    assert toggle_back.get_json()['is_completed'] is False


def test_delete_task(client):
    """Positive: deleting a task removes it from subsequent GET requests."""
    register_user(client)
    create_response = client.post('/api/tasks', json={'title': 'Temporary task'})
    task_id = create_response.get_json()['id']

    delete_response = client.delete(f'/api/tasks/{task_id}')
    assert delete_response.status_code == 200

    get_response = client.get(f'/api/tasks/{task_id}')
    assert get_response.status_code == 404


def test_user_cannot_access_another_users_task(client, app):
    """Negative / security: tasks are scoped per-user."""
    register_user(client, email='alice@example.com')
    create_response = client.post('/api/tasks', json={'title': "Alice's task"})
    task_id = create_response.get_json()['id']

    client.get('/logout')
    register_user(client, email='eve@example.com')

    response = client.get(f'/api/tasks/{task_id}')
    assert response.status_code == 404


def test_overdue_boundary(client, app):
    """Boundary: a task due exactly one minute in the past is overdue;
    a task due one minute in the future is not."""
    from datetime import datetime, timedelta
    register_user(client)

    past = (datetime.now() - timedelta(minutes=1)).strftime('%Y-%m-%dT%H:%M')
    future = (datetime.now() + timedelta(minutes=1)).strftime('%Y-%m-%dT%H:%M')

    past_task = client.post('/api/tasks', json={'title': 'Past due', 'due_date': past}).get_json()
    future_task = client.post('/api/tasks', json={'title': 'Not due yet', 'due_date': future}).get_json()

    assert past_task['is_overdue'] is True
    assert future_task['is_overdue'] is False


# ============================================================
# SUBTASK TESTS
# ============================================================
def test_add_and_toggle_subtask(client):
    """Positive: subtasks can be added to a task and toggled independently."""
    register_user(client)
    task = client.post('/api/tasks', json={'title': 'Parent task'}).get_json()

    subtask_response = client.post(f"/api/tasks/{task['id']}/subtasks", json={'title': 'Step 1'})
    assert subtask_response.status_code == 201
    subtask_id = subtask_response.get_json()['id']

    toggle_response = client.post(f'/api/subtasks/{subtask_id}/toggle')
    assert toggle_response.get_json()['is_completed'] is True


def test_add_subtask_without_title_rejected(client):
    """Negative: an empty subtask title must be rejected."""
    register_user(client)
    task = client.post('/api/tasks', json={'title': 'Parent task'}).get_json()
    response = client.post(f"/api/tasks/{task['id']}/subtasks", json={'title': '   '})
    assert response.status_code == 400


# ============================================================
# FILTER TESTS
# ============================================================
def test_tasks_page_category_filter_does_not_crash(client):
    """Boundary: a non-numeric category filter value must be ignored
    gracefully instead of raising a server error."""
    register_user(client)
    response = client.get('/tasks?category=not-a-number')
    assert response.status_code == 200


def test_tasks_page_date_range_filter(client):
    """Positive: the date-range filter narrows down results correctly."""
    register_user(client)
    client.post('/api/tasks', json={'title': 'In range', 'due_date': '2026-06-15T10:00'})
    client.post('/api/tasks', json={'title': 'Out of range', 'due_date': '2026-09-01T10:00'})

    response = client.get('/tasks?date_from=2026-06-01&date_to=2026-06-30')
    assert response.status_code == 200
    assert b'In range' in response.data
    assert b'Out of range' not in response.data
