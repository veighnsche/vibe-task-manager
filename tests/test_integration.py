import json
from src import database

# --- Integration Tests for app.py --- #
# These tests verify the interaction between web routes and the database/task system.

def test_index_page(client):
    """Integration Test: Verifies that the index page loads and shows tasks."""
    response = client.get('/')
    assert response.status_code == 200
    assert b"Task Manager" in response.data

def test_add_task_flow(client, monkeypatch):
    """Integration Test: Verifies the happy path for adding a new task."""
    # Mock the async task so we don't need a running Celery worker for this test
    class MockAsyncResult:
        def __init__(self, task_id):
            self.id = task_id

    def mock_delay(*args, **kwargs):
        return MockAsyncResult(args[0])

    monkeypatch.setattr('src.tasks.process_task.delay', mock_delay)

    response = client.post('/add_task', data={'description': 'My New Test Task'}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Task added successfully!" in response.data
    assert b"My New Test Task" in response.data
    assert b"pending" in response.data

    db = database.get_db()
    assert len(db['tasks']) == 1
    assert db['tasks']['1']['description'] == 'My New Test Task'

def test_add_task_empty_description(client):
    """Integration Test: Verifies the failure path for adding a task with no description."""
    response = client.post('/add_task', data={'description': ''}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Task description cannot be empty." in response.data
    db = database.get_db()
    assert len(db['tasks']) == 0

def test_login_flow_success(client):
    """Integration Test: Verifies the happy path for user login."""
    response = client.post('/login', data={'username': 'admin', 'password': 'password123'}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Login successful!" in response.data

def test_login_flow_failure(client):
    """Integration Test: Verifies the failure path for user login with wrong credentials."""
    response = client.post('/login', data={'username': 'admin', 'password': 'wrongpassword'}, follow_redirects=True)
    assert response.status_code == 401
    assert b"Invalid credentials." in response.data
