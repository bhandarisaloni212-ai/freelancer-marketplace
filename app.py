"""
GuildBoard — a freelancer marketplace platform
Flask + SQLite

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
"""

import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g, abort
)
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "guildboard.db")
SCHEMA = os.path.join(BASE_DIR, "schema.sql")

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-this-in-production"  # for session cookies

CATEGORIES = [
    "Web Development", "Mobile Apps", "UI/UX Design", "Writing & Content",
    "Data & Analytics", "Video & Animation", "Marketing", "Other"
]

# ---------------------------------------------------------------- database

def get_db():
    """Open a new database connection if there isn't one for the current context."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables from schema.sql (only runs statements; safe to call every start)."""
    db = sqlite3.connect(DATABASE)
    with open(SCHEMA, "r") as f:
        db.executescript(f.read())
    db.commit()
    db.close()


def seed_db_if_empty():
    """Populate a few demo rows so the app isn't empty on first run."""
    db = get_db()
    count = db.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    if count > 0:
        return

    demo_users = [
        ("Aarav Mehta", "aarav.client@example.com", "password123", "client",
         "Startup founder building a D2C brand.", "", None),
        ("Priya Nair", "priya.dev@example.com", "password123", "freelancer",
         "Full-stack developer, 5 yrs experience with Flask & React.",
         "Python, Flask, React, SQL", 1200),
        ("Rohan Das", "rohan.design@example.com", "password123", "freelancer",
         "Product designer who loves clean, usable interfaces.",
         "Figma, UI/UX, Branding", 900),
        ("Sneha Iyer", "sneha.writer@example.com", "password123", "freelancer",
         "Content writer & SEO specialist for tech brands.",
         "Content Writing, SEO, Copywriting", 500),
    ]
    for name, email, pw, role, bio, skills, rate in demo_users:
        db.execute(
            "INSERT INTO users (name, email, password_hash, role, bio, skills, hourly_rate, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (name, email, generate_password_hash(pw), role, bio, skills, rate, datetime.now())
        )
    db.commit()

    client_id = db.execute("SELECT id FROM users WHERE email='aarav.client@example.com'").fetchone()["id"]
    demo_jobs = [
        ("Build a responsive landing page", "Need a clean, modern landing page for our new product launch. Should be mobile-first and fast.",
         "Web Development", 8000, "2026-09-20"),
        ("Design a mobile app UI kit", "Looking for a designer to create a full UI kit (20+ screens) for a fitness tracking app.",
         "UI/UX Design", 15000, "2026-09-30"),
        ("Write 10 blog posts on SaaS marketing", "We need SEO-optimized blog content, ~1200 words each, for our SaaS company blog.",
         "Writing & Content", 6000, "2026-09-15"),
    ]
    for title, desc, cat, budget, deadline in demo_jobs:
        db.execute(
            "INSERT INTO jobs (client_id, title, description, category, budget, deadline, status, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (client_id, title, desc, cat, budget, deadline, "open", datetime.now())
        )
    db.commit()


# ---------------------------------------------------------------- helpers

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return wrapper


def role_required(role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                flash(f"That page is only available to {role}s.", "warning")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def current_user():
    if "user_id" not in session:
        return None
    return get_db().execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()


@app.context_processor
def inject_globals():
    return {"current_user": current_user(), "categories": CATEGORIES}


# ---------------------------------------------------------------- routes: public

@app.route("/")
def index():
    db = get_db()
    stats = {
        "jobs": db.execute("SELECT COUNT(*) c FROM jobs").fetchone()["c"],
        "freelancers": db.execute("SELECT COUNT(*) c FROM users WHERE role='freelancer'").fetchone()["c"],
        "clients": db.execute("SELECT COUNT(*) c FROM users WHERE role='client'").fetchone()["c"],
        "proposals": db.execute("SELECT COUNT(*) c FROM proposals").fetchone()["c"],
    }
    recent_jobs = db.execute(
        "SELECT jobs.*, users.name AS client_name, "
        "(SELECT COUNT(*) FROM proposals WHERE proposals.job_id = jobs.id) AS proposal_count "
        "FROM jobs JOIN users ON jobs.client_id = users.id "
        "ORDER BY jobs.created_at DESC LIMIT 6"
    ).fetchall()
    top_freelancers = db.execute(
        "SELECT * FROM users WHERE role='freelancer' ORDER BY id DESC LIMIT 4"
    ).fetchall()
    return render_template("index.html", stats=stats, recent_jobs=recent_jobs, top_freelancers=top_freelancers)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form["role"]
        bio = request.form.get("bio", "").strip()
        skills = request.form.get("skills", "").strip()
        rate = request.form.get("hourly_rate") or None

        errors = []
        if not name or not email or not password:
            errors.append("Name, email and password are required.")
        if role not in ("client", "freelancer"):
            errors.append("Choose a valid role.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            errors.append("An account with that email already exists.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("register.html", form=request.form)

        db.execute(
            "INSERT INTO users (name, email, password_hash, role, bio, skills, hourly_rate, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (name, email, generate_password_hash(password), role, bio, skills, rate, datetime.now())
        )
        db.commit()
        flash("Account created! You can sign in now.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["name"] = user["name"]
            flash(f"Welcome back, {user['name'].split()[0]}!", "success")
            nxt = request.args.get("next")
            return redirect(nxt or url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You've been signed out.", "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------- routes: jobs

@app.route("/jobs")
def browse_jobs():
    db = get_db()
    category = request.args.get("category", "")
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "open")

    sql = (
        "SELECT jobs.*, users.name AS client_name, "
        "(SELECT COUNT(*) FROM proposals WHERE proposals.job_id = jobs.id) AS proposal_count "
        "FROM jobs JOIN users ON jobs.client_id = users.id WHERE 1=1 "
    )
    params = []
    if category:
        sql += " AND jobs.category = ?"
        params.append(category)
    if q:
        sql += " AND (jobs.title LIKE ? OR jobs.description LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    if status in ("open", "in_progress", "completed"):
        sql += " AND jobs.status = ?"
        params.append(status)
    sql += " ORDER BY jobs.created_at DESC"

    jobs = db.execute(sql, params).fetchall()
    return render_template("browse_jobs.html", jobs=jobs, category=category, q=q, status=status)


@app.route("/jobs/new", methods=["GET", "POST"])
@login_required
@role_required("client")
def post_job():
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        category = request.form["category"]
        budget = request.form.get("budget") or 0
        deadline = request.form.get("deadline") or None

        if not title or not description:
            flash("Title and description are required.", "danger")
            return render_template("post_job.html", form=request.form)

        db = get_db()
        db.execute(
            "INSERT INTO jobs (client_id, title, description, category, budget, deadline, status, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (session["user_id"], title, description, category, budget, deadline, "open", datetime.now())
        )
        db.commit()
        flash("Job posted! Freelancers can now send proposals.", "success")
        return redirect(url_for("dashboard"))
    return render_template("post_job.html", form={})


@app.route("/jobs/<int:job_id>")
def job_detail(job_id):
    db = get_db()
    job = db.execute(
        "SELECT jobs.*, users.name AS client_name, users.id AS client_id "
        "FROM jobs JOIN users ON jobs.client_id = users.id WHERE jobs.id = ?", (job_id,)
    ).fetchone()
    if not job:
        abort(404)

    proposals = []
    my_proposal = None
    if "user_id" in session:
        if session["role"] == "client" and session["user_id"] == job["client_id"]:
            proposals = db.execute(
                "SELECT proposals.*, users.name AS freelancer_name, users.skills, users.hourly_rate "
                "FROM proposals JOIN users ON proposals.freelancer_id = users.id "
                "WHERE proposals.job_id = ? ORDER BY proposals.created_at DESC", (job_id,)
            ).fetchall()
        elif session["role"] == "freelancer":
            my_proposal = db.execute(
                "SELECT * FROM proposals WHERE job_id = ? AND freelancer_id = ?",
                (job_id, session["user_id"])
            ).fetchone()

    reviews = db.execute(
        "SELECT reviews.*, users.name AS reviewer_name FROM reviews "
        "JOIN users ON reviews.reviewer_id = users.id WHERE reviews.job_id = ?", (job_id,)
    ).fetchall()

    return render_template(
        "job_detail.html", job=job, proposals=proposals,
        my_proposal=my_proposal, reviews=reviews
    )


@app.route("/jobs/<int:job_id>/propose", methods=["POST"])
@login_required
@role_required("freelancer")
def submit_proposal(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job or job["status"] != "open":
        flash("This job is no longer accepting proposals.", "warning")
        return redirect(url_for("job_detail", job_id=job_id))

    existing = db.execute(
        "SELECT id FROM proposals WHERE job_id = ? AND freelancer_id = ?",
        (job_id, session["user_id"])
    ).fetchone()
    if existing:
        flash("You've already sent a proposal for this job.", "warning")
        return redirect(url_for("job_detail", job_id=job_id))

    cover_letter = request.form["cover_letter"].strip()
    bid_amount = request.form["bid_amount"]

    db.execute(
        "INSERT INTO proposals (job_id, freelancer_id, cover_letter, bid_amount, status, created_at) "
        "VALUES (?,?,?,?,?,?)",
        (job_id, session["user_id"], cover_letter, bid_amount, "pending", datetime.now())
    )
    db.commit()
    flash("Proposal sent to the client!", "success")
    return redirect(url_for("job_detail", job_id=job_id))


@app.route("/proposals/<int:proposal_id>/accept", methods=["POST"])
@login_required
@role_required("client")
def accept_proposal(proposal_id):
    db = get_db()
    proposal = db.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
    if not proposal:
        abort(404)
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (proposal["job_id"],)).fetchone()
    if job["client_id"] != session["user_id"]:
        abort(403)

    db.execute("UPDATE proposals SET status = 'accepted' WHERE id = ?", (proposal_id,))
    db.execute(
        "UPDATE proposals SET status = 'rejected' WHERE job_id = ? AND id != ?",
        (job["id"], proposal_id)
    )
    db.execute("UPDATE jobs SET status = 'in_progress' WHERE id = ?", (job["id"],))
    db.commit()
    flash("Proposal accepted. The job is now in progress.", "success")
    return redirect(url_for("job_detail", job_id=job["id"]))


@app.route("/jobs/<int:job_id>/complete", methods=["POST"])
@login_required
@role_required("client")
def complete_job(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job or job["client_id"] != session["user_id"]:
        abort(403)
    db.execute("UPDATE jobs SET status = 'completed' WHERE id = ?", (job_id,))
    db.commit()
    flash("Job marked as completed. You can now leave a review.", "success")
    return redirect(url_for("job_detail", job_id=job_id))


@app.route("/jobs/<int:job_id>/review", methods=["POST"])
@login_required
def leave_review(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job or job["status"] != "completed":
        flash("You can only review completed jobs.", "warning")
        return redirect(url_for("job_detail", job_id=job_id))

    accepted = db.execute(
        "SELECT * FROM proposals WHERE job_id = ? AND status = 'accepted'", (job_id,)
    ).fetchone()
    if not accepted:
        flash("No accepted freelancer found for this job.", "warning")
        return redirect(url_for("job_detail", job_id=job_id))

    if session["user_id"] == job["client_id"]:
        reviewee_id = accepted["freelancer_id"]
    elif session["user_id"] == accepted["freelancer_id"]:
        reviewee_id = job["client_id"]
    else:
        abort(403)

    rating = int(request.form["rating"])
    comment = request.form.get("comment", "").strip()
    db.execute(
        "INSERT INTO reviews (job_id, reviewer_id, reviewee_id, rating, comment, created_at) "
        "VALUES (?,?,?,?,?,?)",
        (job_id, session["user_id"], reviewee_id, rating, comment, datetime.now())
    )
    db.commit()
    flash("Thanks for your review!", "success")
    return redirect(url_for("job_detail", job_id=job_id))


# ---------------------------------------------------------------- routes: dashboard & profile

@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    if session["role"] == "client":
        jobs = db.execute(
            "SELECT jobs.*, (SELECT COUNT(*) FROM proposals WHERE proposals.job_id = jobs.id) AS proposal_count "
            "FROM jobs WHERE client_id = ? ORDER BY created_at DESC", (session["user_id"],)
        ).fetchall()
        return render_template("dashboard_client.html", jobs=jobs)
    else:
        proposals = db.execute(
            "SELECT proposals.*, jobs.title, jobs.status AS job_status, jobs.budget, jobs.id AS job_id "
            "FROM proposals JOIN jobs ON proposals.job_id = jobs.id "
            "WHERE proposals.freelancer_id = ? ORDER BY proposals.created_at DESC", (session["user_id"],)
        ).fetchall()
        return render_template("dashboard_freelancer.html", proposals=proposals)


@app.route("/profile/<int:user_id>")
def view_profile(user_id):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        abort(404)
    reviews = db.execute(
        "SELECT reviews.*, users.name AS reviewer_name FROM reviews "
        "JOIN users ON reviews.reviewer_id = users.id WHERE reviewee_id = ? ORDER BY reviews.created_at DESC",
        (user_id,)
    ).fetchall()
    avg_rating = db.execute(
        "SELECT AVG(rating) a FROM reviews WHERE reviewee_id = ?", (user_id,)
    ).fetchone()["a"]
    completed_jobs = None
    if user["role"] == "freelancer":
        completed_jobs = db.execute(
            "SELECT jobs.* FROM jobs JOIN proposals ON jobs.id = proposals.job_id "
            "WHERE proposals.freelancer_id = ? AND proposals.status = 'accepted'", (user_id,)
        ).fetchall()
    return render_template(
        "profile.html", profile_user=user, reviews=reviews,
        avg_rating=avg_rating, completed_jobs=completed_jobs
    )


@app.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    db = get_db()
    if request.method == "POST":
        bio = request.form.get("bio", "").strip()
        skills = request.form.get("skills", "").strip()
        rate = request.form.get("hourly_rate") or None
        db.execute(
            "UPDATE users SET bio = ?, skills = ?, hourly_rate = ? WHERE id = ?",
            (bio, skills, rate, session["user_id"])
        )
        db.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("view_profile", user_id=session["user_id"]))
    return render_template("edit_profile.html")


# ---------------------------------------------------------------- errors

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    if not os.path.exists(DATABASE):
        init_db()
    else:
        init_db()  # safe: CREATE TABLE IF NOT EXISTS
    with app.app_context():
        seed_db_if_empty()
    app.run(debug=True)
