import json
import logging
import os
from threading import Lock

DB_FILE = 'proof_bundle/db.json'
lock = Lock()

DEFAULT_DB = {
    "users": {
        "admin": "password123" # For demonstration only. NEVER do this in production.
    },
    "tasks": {},
    "next_task_id": 1
}

def get_db():
    """Loads the database from a JSON file."""
    with lock:
        if not os.path.exists(DB_FILE):
            with open(DB_FILE, 'w') as f:
                json.dump(DEFAULT_DB, f, indent=2)
            logging.info("DATABASE: Created new database file.")
            return DEFAULT_DB
        
        try:
            with open(DB_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logging.error(f"DATABASE: Error reading DB file: {e}. Recreating.")
            with open(DB_FILE, 'w') as f:
                json.dump(DEFAULT_DB, f, indent=2)
            return DEFAULT_DB

def save_db(db_instance):
    """Saves the database to a JSON file."""
    with lock:
        try:
            with open(DB_FILE, 'w') as f:
                json.dump(db_instance, f, indent=2)
        except IOError as e:
            logging.error(f"DATABASE: Could not write to DB file: {e}")

def update_task_status(task_id: int, status: str):
    """Updates the status of a specific task."""
    db = get_db()
    if str(task_id) in db['tasks']:
        db['tasks'][str(task_id)]['status'] = status
        save_db(db)
        logging.info(f"DATABASE: Updated task {task_id} to status '{status}'.")
        return True
    logging.warning(f"DATABASE: Task {task_id} not found for status update.")
    return False
