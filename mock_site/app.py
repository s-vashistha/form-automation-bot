"""
Mock site simulating a login-protected, multi-step form workflow:
  1. Login (sets a session cookie)
  2. Step 1: applicant details
  3. Step 2: role preferences
  4. Step 3: review & submit
  5. Confirmation page + "my submissions" history table (session-protected)

This mirrors real-world scraping/automation targets that require authentication
and multi-step form submission — exactly what the JD's "forms" and
"cookies/sessions" requirements describe.
"""
import sqlite3
import os
from flask import Flask, request, session, redirect, url_for, render_template, jsonify

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-production"

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "database", "submissions.db")

VALID_USERS = {"demo_user": "demo_pass123"}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            full_name TEXT,
            email TEXT,
            phone TEXT,
            preferred_role TEXT,
            experience_years INTEGER,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def login_required(view):
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if VALID_USERS.get(username) == password:
            session["logged_in"] = True
            session["username"] = username
            session["form_data"] = {}
            return redirect(url_for("step1"))
        error = "Invalid username or password"
    return render_template("login.html", error=error)


@app.route("/form/step1", methods=["GET", "POST"])
@login_required
def step1():
    if request.method == "POST":
        data = session.get("form_data", {})
        data["full_name"] = request.form.get("full_name")
        data["email"] = request.form.get("email")
        data["phone"] = request.form.get("phone")
        session["form_data"] = data
        return redirect(url_for("step2"))
    return render_template("step1.html")


@app.route("/form/step2", methods=["GET", "POST"])
@login_required
def step2():
    if request.method == "POST":
        data = session.get("form_data", {})
        data["preferred_role"] = request.form.get("preferred_role")
        data["experience_years"] = request.form.get("experience_years")
        session["form_data"] = data
        return redirect(url_for("review"))
    return render_template("step2.html")


@app.route("/form/review", methods=["GET", "POST"])
@login_required
def review():
    data = session.get("form_data", {})
    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO submissions (username, full_name, email, phone, preferred_role, experience_years)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session["username"], data.get("full_name"), data.get("email"),
            data.get("phone"), data.get("preferred_role"), data.get("experience_years"),
        ))
        conn.commit()
        conn.close()
        session["form_data"] = {}
        return redirect(url_for("confirmation"))
    return render_template("review.html", data=data)


@app.route("/form/confirmation")
@login_required
def confirmation():
    return render_template("confirmation.html")


@app.route("/submissions")
@login_required
def my_submissions():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM submissions WHERE username = ? ORDER BY submitted_at DESC",
        (session["username"],)
    ).fetchall()
    conn.close()
    return render_template("submissions.html", submissions=rows)


@app.route("/api/session-check")
def session_check():
    """Lets the automation script verify its session/cookie is still valid."""
    return jsonify({"logged_in": bool(session.get("logged_in")), "username": session.get("username")})


if __name__ == "__main__":
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    init_db()
    app.run(port=6003, debug=False)
