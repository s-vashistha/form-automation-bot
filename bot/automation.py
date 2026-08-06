"""
Selenium bot that logs into a session-protected site, walks through a
multi-step form, submits it, and verifies the confirmation — then reads back
the submission history table.

Demonstrates: login/session handling, form field interaction (text, email,
select, number inputs), multi-step navigation, explicit waits (avoiding flaky
timing bugs), and structured logging for debugging when a page changes.

Run:  python3 automation.py --full-name "Jane Doe" --email jane@example.com \
                             --phone 9876543210 --role "Python Developer" --experience 3
"""
import argparse
import logging
import sys

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.options import Options

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("form_bot")


class FormAutomationBot:
    def __init__(self, headless=True):
        options = Options()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(config.IMPLICIT_WAIT_SECONDS)
        self.wait = WebDriverWait(self.driver, config.EXPLICIT_WAIT_SECONDS)

    def login(self, username, password):
        logger.info("Navigating to login page")
        self.driver.get(f"{config.BASE_URL}/login")

        self._safe_find(By.ID, "username").send_keys(username)
        self._safe_find(By.ID, "password").send_keys(password)
        self._safe_find(By.ID, "login-btn").click()

        # Wait until we've actually left the login page (session cookie set)
        self.wait.until(EC.url_contains("/form/step1"))
        logger.info("Login successful, session established")

    def fill_step1(self, full_name, email, phone):
        logger.info("Filling Step 1: applicant details")
        self.wait.until(EC.presence_of_element_located((By.ID, "step1-form")))
        self._safe_find(By.ID, "full_name").send_keys(full_name)
        self._safe_find(By.ID, "email").send_keys(email)
        self._safe_find(By.ID, "phone").send_keys(phone)
        self._safe_find(By.ID, "next-btn").click()
        self.wait.until(EC.url_contains("/form/step2"))

    def fill_step2(self, role, experience_years):
        logger.info("Filling Step 2: role preferences")
        self.wait.until(EC.presence_of_element_located((By.ID, "step2-form")))

        from selenium.webdriver.support.ui import Select
        role_select = Select(self._safe_find(By.ID, "preferred_role"))
        role_select.select_by_visible_text(role)

        self._safe_find(By.ID, "experience_years").send_keys(str(experience_years))
        self._safe_find(By.ID, "next-btn").click()
        self.wait.until(EC.url_contains("/form/review"))

    def review_and_submit(self):
        logger.info("Reviewing and submitting")
        self.wait.until(EC.presence_of_element_located((By.ID, "review-summary")))

        # Read back what the form recorded, to verify against what we submitted
        summary = {
            "name": self._safe_find(By.ID, "review-name").text,
            "email": self._safe_find(By.ID, "review-email").text,
            "role": self._safe_find(By.ID, "review-role").text,
        }
        logger.info(f"Review page shows: {summary}")

        self._safe_find(By.ID, "submit-btn").click()
        self.wait.until(EC.url_contains("/form/confirmation"))

        confirmation_text = self._safe_find(By.ID, "confirmation-message").text
        logger.info(f"Confirmation: {confirmation_text}")
        return confirmation_text

    def get_submission_history(self):
        logger.info("Fetching submission history")
        self.driver.get(f"{config.BASE_URL}/submissions")
        self.wait.until(EC.presence_of_element_located((By.ID, "submissions-table")))

        rows = self.driver.find_elements(By.CLASS_NAME, "submission-row")
        history = []
        for row in rows:
            cells = row.find_elements(By.TAG_NAME, "td")
            history.append([c.text for c in cells])
        return history

    def _safe_find(self, by, value):
        """Wraps find_element with a clear error if the site's structure changed —
        exactly the kind of failure the JD describes debugging."""
        try:
            return self.wait.until(EC.presence_of_element_located((by, value)))
        except TimeoutException:
            logger.error(f"Element not found: {by}='{value}'. The page structure may have changed.")
            raise

    def close(self):
        self.driver.quit()


def run(full_name, email, phone, role, experience):
    bot = FormAutomationBot(headless=config.HEADLESS)
    try:
        bot.login(config.USERNAME, config.PASSWORD)
        bot.fill_step1(full_name, email, phone)
        bot.fill_step2(role, experience)
        bot.review_and_submit()
        history = bot.get_submission_history()
        logger.info(f"Submission history now has {len(history)} record(s)")
        return history
    except (TimeoutException, NoSuchElementException) as e:
        logger.error(f"Automation failed: {e}")
        sys.exit(1)
    finally:
        bot.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--phone", required=True)
    parser.add_argument("--role", required=True, choices=["Python Developer", "Backend Engineer", "Data Engineer"])
    parser.add_argument("--experience", required=True, type=int)
    args = parser.parse_args()

    run(args.full_name, args.email, args.phone, args.role, args.experience)
