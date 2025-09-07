import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- End-to-End (E2E) Tests --- #
# These tests simulate full user journeys in a live browser environment.
# They are critical for generating visual evidence (screenshots).

def test_e2e_full_user_flow(live_server, browser, clean_db):
    """E2E Test: Simulates a user logging in, adding a task, and seeing it get processed."""
    
    # Step 1: Navigate to the site
    browser.get(live_server)
    browser.take_screenshot("01_e2e_initial_page_load")
    assert "Task Manager" in browser.title

    # Step 2: Navigate to the login page
    browser.find_element(By.LINK_TEXT, "Login").click()
    WebDriverWait(browser, 5).until(EC.presence_of_element_located((By.ID, "username")))
    browser.take_screenshot("02_e2e_login_page")

    # Step 3: Attempt a failed login
    browser.find_element(By.ID, "username").send_keys("admin")
    browser.find_element(By.ID, "password").send_keys("wrongpassword")
    browser.take_screenshot("03_e2e_login_attempt_fail_creds")
    browser.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    
    # Verify failure message
    WebDriverWait(browser, 5).until(EC.presence_of_element_located((By.CLASS_NAME, "alert-danger")))
    browser.take_screenshot("04_e2e_login_attempt_fail_result")
    assert "Invalid credentials" in browser.page_source

    # Step 4: Attempt a successful login
    browser.find_element(By.ID, "username").clear()
    browser.find_element(By.ID, "username").send_keys("admin")
    browser.find_element(By.ID, "password").clear()
    browser.find_element(By.ID, "password").send_keys("password123")
    browser.take_screenshot("05_e2e_login_attempt_success_creds")
    browser.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    # Verify success and redirection to index
    WebDriverWait(browser, 5).until(EC.presence_of_element_located((By.CLASS_NAME, "alert-success")))
    browser.take_screenshot("06_e2e_login_attempt_success_result")
    assert "Login successful!" in browser.page_source

    # Step 5: Add a new task
    task_description = "E2E Test Task - Process via Celery"
    browser.find_element(By.ID, "description").send_keys(task_description)
    browser.take_screenshot("07_e2e_add_task_form_filled")
    browser.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    # Verify the task appears in the list as 'pending'
    WebDriverWait(browser, 5).until(EC.text_to_be_present_in_element((By.CLASS_NAME, "list-group"), task_description))
    browser.take_screenshot("08_e2e_add_task_pending_result")
    assert task_description in browser.page_source
    assert "pending" in browser.page_source

    # Step 6: Poll the page until the async task completes
    # The async task is hardcoded to take 5 seconds. We will poll for up to 15 seconds.
    end_time = time.time() + 15
    completed = False
    while time.time() < end_time:
        browser.refresh()
        try:
            WebDriverWait(browser, 2).until(
                EC.text_to_be_present_in_element((By.XPATH, "//li[contains(., 'E2E Test Task') and contains(., 'completed')]"), "completed")
            )
            completed = True
            break
        except:
            time.sleep(1) # Wait a second before retrying

    browser.take_screenshot("09_e2e_add_task_completed_result")
    assert completed, "Task did not switch to 'completed' status in time."
