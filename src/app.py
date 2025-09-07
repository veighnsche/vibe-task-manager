import logging
import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from . import database
from . import tasks

# Configure logging to write to the path expected by the CI script.
if not os.path.exists('proof_bundle/logs'):
    os.makedirs('proof_bundle/logs')
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("proof_bundle/logs/app.log"),
        logging.StreamHandler()
    ]
)

app = Flask(__name__)
app.secret_key = os.urandom(24)

# The database is managed by the `database` module.
# It uses a JSON file (`proof_bundle/db.json`) for persistence.

# --- Routes --- #

@app.route('/')
def index():
    """Main page, shows the list of tasks."""
    logging.info("FLOW: index - Rendering main page.")
    db = database.get_db()
    return render_template('index.html', tasks=db['tasks'].values())

@app.route('/login', methods=['GET', 'POST'])
def login():
    """A security-sensitive checkpoint for user authentication."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        logging.info(f"SECURITY: Attempting login for user '{username}'.")
        
        # WARNING: Plaintext password comparison for demonstration only.
        # This is a security anti-pattern.
        db = database.get_db()
        if db['users'].get(username) == password:
            logging.info(f"SECURITY: Login successful for user '{username}'.")
            flash('Login successful!', 'success')
            # In a real app, you would set a session cookie here.
            return redirect(url_for('index'))
        else:
            logging.warning(f"SECURITY: Failed login attempt for user '{username}'.")
            flash('Invalid credentials.', 'danger')
            return render_template('login.html'), 401

    logging.info("FLOW: login - Rendering login page.")
    return render_template('login.html')

@app.route('/add_task', methods=['POST'])
def add_task():
    """Adds a new task and kicks off an async job."""
    description = request.form.get('description')
    if not description:
        logging.warning("FLOW: add_task - Failed to add task: description empty.")
        flash('Task description cannot be empty.', 'warning')
        return redirect(url_for('index'))

    db = database.get_db()
    task_id = db['next_task_id']
    
    task = {
        'id': task_id,
        'description': description,
        'status': 'pending'
    }
    db['tasks'][str(task_id)] = task # Use string key for JSON compatibility
    db['next_task_id'] += 1
    database.save_db(db)
    
    logging.info(f"FLOW: add_task - New task '{description}' (ID: {task_id}) created.")

    # Kick off the asynchronous processing task
    tasks.process_task.delay(task_id)
    logging.info(f"FLOW: add_task - Dispatched task {task_id} for async processing.")

    flash('Task added successfully!', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Ensure proof_bundle directory exists
    if not os.path.exists('proof_bundle'):
        os.makedirs('proof_bundle')
    app.run(debug=True)
