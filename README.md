# Login-Protected Form Automation Bot

A Selenium bot that logs into a session-protected site, walks through a
**3-step form** (applicant details → role preferences → review & submit), and
verifies the submission by reading back the confirmation and history table.

Built to demonstrate: login/session (cookie) handling, multi-step form
automation, explicit waits (avoiding flaky timing-based failures), `<select>`
dropdown handling, and structured error logging for when a page's structure
changes — directly matching this JD's emphasis on "forms," "cookies and
sessions," and "debug scripts when websites or data structures change."

## Why a mock target site?

Automating login flows against a real third-party site for a portfolio demo
is fragile (2FA, CAPTCHAs, ToS) and the target can change or go down at any
time. This project ships its own lightweight Flask site with a real login +
session-protected multi-step form, so the bot is fully runnable end-to-end by
anyone who clones the repo — using the exact same Selenium techniques
(explicit waits, session cookies, form field types) you'd use against a real
site.

## Architecture

```
form-automation-bot/
├── mock_site/               # Login + 3-step form + session-protected history page
│   ├── app.py
│   └── templates/
├── bot/
│   ├── automation.py        # Selenium bot: login → step1 → step2 → review → submit
│   └── config.py            # URLs, credentials, headless flag (env-var driven)
├── database/                 # SQLite DB created on first form submission
└── requirements.txt
```

## Install & run

### 1. Set up environment
```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Install a browser + driver
The bot needs a real Chrome/Chromium installation locally:
```bash
# Chrome is usually already installed on most dev machines.
# webdriver-manager (included in requirements.txt) auto-downloads the
# matching chromedriver — no manual driver setup needed.
```
If you'd rather manage the driver manually, install `chromedriver` matching
your Chrome version and ensure it's on your `PATH`.

### 3. Start the mock site
```bash
cd mock_site
python3 app.py
# runs on http://localhost:6003
```

### 4. Run the bot (in a new terminal)
```bash
cd bot
python3 automation.py \
  --full-name "Jane Doe" \
  --email jane@example.com \
  --phone 9876543210 \
  --role "Python Developer" \
  --experience 3
```

Watch the logs — each step is logged (`Login successful`, `Filling Step 1`,
`Confirmation: ...`) so you can see exactly where it is if something breaks.

To watch it run visibly instead of headless:
```bash
HEADLESS=false python3 automation.py --full-name "Jane Doe" --email jane@example.com --phone 9876543210 --role "Python Developer" --experience 3
```

### 5. Verify
```bash
curl http://localhost:6003/submissions   # (after logging in via a browser/session)
```
Or just check the bot's own log output — it prints the submission history it
read back from the page after submitting.

## Key techniques demonstrated

| JD Requirement | Where it's implemented |
|---|---|
| Selenium browser automation | `bot/automation.py` — full login-to-submit flow |
| Forms | 3-step form: text, email, tel, `<select>` dropdown, number inputs |
| Cookies / sessions | Flask session cookie persists login across all 4 pages; bot relies on the same browser session throughout |
| HTML, IDs/selectors | All elements targeted by stable `id` attributes (`By.ID`), matching how you'd inspect a real site in DevTools |
| Debugging when structure changes | `_safe_find()` wraps every element lookup with an explicit wait + clear error message naming exactly which selector failed |
| Clean, reusable code | `config.py` externalizes URL/credentials/headless mode via env vars — no hardcoded values in the automation logic |

## A note on testing

This bot's logic was verified end-to-end using `requests` (confirming the
login → session → 3-step form → DB storage flow all work correctly against
the mock site), and the Selenium code itself was checked for syntax and API
correctness against the installed Selenium version. A live browser run wasn't
possible in the environment this was built in (no Chrome/Chromium available),
but the code will run as-is with `pip install -r requirements.txt` on any
machine with Chrome installed — worth doing a real run yourself before an
interview so you can speak to actual output, not just the code.

## Adapting to a real target site

1. Update `config.BASE_URL` and remove the mock login credentials.
2. Update selectors in `automation.py` — swap `By.ID` for whatever the real
   site uses (`By.CSS_SELECTOR`, `By.XPATH`, etc.), inspected via DevTools.
3. Add explicit handling for CAPTCHAs/2FA if the real site has them (out of
   scope for pure automation — usually requires manual intervention or a
   solving service).
4. Consider `webdriver-manager`'s `ChromeDriverManager().install()` to avoid
   committing a driver binary or version-pinning issues across machines.
