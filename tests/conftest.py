import json
import os
import threading
import time
import subprocess
import docker

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from werkzeug.serving import make_server

from src.app import app as flask_app
from src.database import DB_FILE, DEFAULT_DB, save_db

@pytest.fixture(scope='session')
def app():
    """Create and configure a new app instance for each test session."""
    flask_app.config.update({
        "TESTING": True,
        "SECRET_KEY": "testing"
    })

    # Ensure the proof_bundle directory exists for logging and db file
    if not os.path.exists('proof_bundle'):
        os.makedirs('proof_bundle')

    yield flask_app

@pytest.fixture()
def client(app):
    """A test client for the app."""
    return app.test_client()

@pytest.fixture(autouse=True)
def clean_db():
    """Ensure the database is in a clean state before each test."""
    # Save a clean version of the DB before the test runs
    save_db(DEFAULT_DB)
    yield
    # The test runs now
    # After the test, clean up by resetting the DB again
    save_db(DEFAULT_DB)


class ServerThread(threading.Thread):
    def __init__(self, app, port=5000):
        threading.Thread.__init__(self)
        self.server = make_server('127.0.0.1', port, app)
        self.ctx = app.app_context()
        self.ctx.push()

    def run(self):
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()

@pytest.fixture(scope='session')
def redis_container():
    """Manages a Redis Docker container for the test session."""
    try:
        client = docker.from_env()
        client.ping() # Check for a valid connection
    except docker.errors.DockerException:
        pytest.fail(
            "Failed to connect to the Docker daemon. "
            "Please ensure Docker is running and that you have the necessary permissions. "
            "On Linux, you may need to add your user to the 'docker' group: `sudo usermod -aG docker $USER`"
        )
    container_name = "vibe-redis-test"

    try:
        # Stop and remove any existing container with the same name
        old_container = client.containers.get(container_name)
        old_container.stop()
        old_container.remove()
    except docker.errors.NotFound:
        pass # Container doesn't exist, which is fine

    container = client.containers.run(
        "redis:latest",
        name=container_name,
        ports={'6379/tcp': 6379},
        detach=True,
    )

    # Wait for the container to be ready
    time.sleep(5) # A simple but effective way to wait for Redis to initialize

    yield container

    # Teardown: stop and remove the container
    container.stop()
    container.remove()

@pytest.fixture(scope='session')
def celery_worker(redis_container):
    """Starts a Celery worker in a background process for the test session."""
    # Ensure the virtual environment's Python is used for the Celery worker
    venv_python = os.path.join(os.getcwd(), 'venv', 'bin', 'python')
    command = [
        venv_python, '-m',
        'celery',
        '-A', 'src.tasks',
        'worker',
        '--loglevel=INFO'
    ]

    # Start the worker process
    worker_process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Give the worker a moment to initialize
    time.sleep(5)

    yield worker_process

    # Teardown: terminate the worker process
    worker_process.terminate()
    worker_process.wait(timeout=10) # Wait for graceful shutdown

@pytest.fixture(scope='session')
def live_server(app, celery_worker): # Depends on celery_worker now
    """Starts the Flask app in a background thread for E2E tests."""
    server = ServerThread(app)
    server.start()
    time.sleep(1) # Give the server a moment to start
    yield 'http://127.0.0.1:5000'
    server.shutdown()

@pytest.fixture(scope='session')
def browser():
    """Manages a Selenium WebDriver instance for E2E tests."""
    screenshot_dir = 'proof_bundle/screenshots'
    if not os.path.exists(screenshot_dir):
        os.makedirs(screenshot_dir)

    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    driver = webdriver.Chrome(options=options)
    driver.set_window_size(1280, 800)

    # Attach a helper function to the driver for easier screenshotting
    def take_screenshot(name: str):
        # Sanitize the name to be a valid filename
        safe_name = "".join([c for c in name if c.isalpha() or c.isdigit() or c in (' ', '_')]).rstrip()
        path = os.path.join(screenshot_dir, f"{safe_name}.png")
        driver.save_screenshot(path)
        return path
    
    driver.take_screenshot = take_screenshot

    yield driver
    
    driver.quit()
