import os
import time
import logging
from celery import Celery
from . import database

# Configure Celery to use Redis as the message broker and result backend.
# The broker URL can be overridden by an environment variable.
celery = Celery(
    __name__,
    broker=os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    backend=os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
)

@celery.task
def process_task(task_id: int):
    """
    An asynchronous task that simulates a time-bound operation.
    It waits for 5 seconds, then updates the task status to 'completed'.
    If an error occurs, it sets the status to 'failed'.
    """
    logging.info(f"ASYNC: Starting processing for task {task_id}.")
    
    try:
        # Simulate work (e.g., an API call, heavy computation)
        time.sleep(5)
        
        # Update the task's status in the persistent database
        updated = database.update_task_status(task_id, 'completed')
        
        if updated:
            logging.info(f"ASYNC: Successfully completed processing for task {task_id}.")
        else:
            # This can happen if the task was deleted before completion
            logging.warning(f"ASYNC: Failed to update status for task {task_id} after processing (task may no longer exist).")
            
    except Exception as e:
        logging.error(f"ASYNC: An unexpected error occurred while processing task {task_id}: {e}")
        database.update_task_status(task_id, 'failed')

    return True
