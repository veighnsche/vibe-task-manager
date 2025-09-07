import os
import json
from src import database

# --- Unit Tests for database.py --- #
# These tests verify the correctness of individual functions in isolation.

def test_get_db_creates_new_file(clean_db):
    """Unit Test: Verifies that get_db creates a new DB file if it doesn't exist."""
    if os.path.exists(database.DB_FILE):
        os.remove(database.DB_FILE)
    
    db = database.get_db()
    
    assert os.path.exists(database.DB_FILE)
    assert db == database.DEFAULT_DB

def test_save_and_get_db(clean_db):
    """Unit Test: Verifies that data saved to the DB can be retrieved correctly."""
    db = database.get_db()
    db['next_task_id'] = 999
    database.save_db(db)
    
    retrieved_db = database.get_db()
    assert retrieved_db['next_task_id'] == 999

def test_update_task_status(clean_db):
    """Unit Test: Verifies that a task's status can be updated correctly."""
    db = database.get_db()
    task_id = db['next_task_id']
    db['tasks'][str(task_id)] = {'id': task_id, 'description': 'Test Task', 'status': 'pending'}
    db['next_task_id'] += 1
    database.save_db(db)

    success = database.update_task_status(task_id, 'completed')
    assert success

    updated_db = database.get_db()
    assert updated_db['tasks'][str(task_id)]['status'] == 'completed'

def test_update_nonexistent_task(clean_db):
    """Unit Test: Verifies that updating a non-existent task fails gracefully."""
    success = database.update_task_status(999, 'completed')
    assert not success
