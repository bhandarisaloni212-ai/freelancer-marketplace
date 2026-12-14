# GuildBoard — Freelancer Marketplace

A full-stack web platform where clients post jobs and freelancers bid on them,
built with **Flask**, **SQLite**, and **HTML/CSS/JS**.

## Tech stack

| Layer     | Technology                          |
|-----------|--------------------------------------|
| Frontend  | HTML5, CSS3 (custom design system), vanilla JS |
| Backend   | Python 3, Flask                      |
| Database  | SQLite                               |
| Auth      | Flask sessions + Werkzeug password hashing |

## Features

- **Two account types**: client and freelancer, chosen at signup
- **Job posting**: clients post jobs with title, description, category, budget, deadline
- **Browsing & search**: filter jobs by category, status, and keyword
- **Proposals**: freelancers bid with a cover letter and amount
- **Accept flow**: client accepts one proposal → job moves to "in progress", other proposals are auto-rejected
- **Completion & reviews**: client marks a job complete; both sides can leave a 1–5 star review
- **Profiles**: public profile pages showing bio, skills, hourly rate, completed jobs, and reviews
- **Dashboards**: role-specific dashboard (client sees posted jobs, freelancer sees sent proposals)
- **Seeded demo data** so the app isn't empty on first run

## Database schema

Four core tables, related by foreign keys:

```
users        (id, name, email UNIQUE, password_hash, role, bio, skills, hourly_rate, created_at)
jobs         (id, client_id -> users.id, title, description, category, budget, deadline, status, created_at)
proposals    (id, job_id -> jobs.id, freelancer_id -> users.id, cover_letter, bid_amount, status, created_at)
reviews      (id, job_id -> jobs.id, reviewer_id -> users.id, reviewee_id -> users.id, rating, comment, created_at)
```

See `schema.sql` for full column types, constraints (`CHECK`, `UNIQUE`, `FOREIGN KEY ... ON DELETE CASCADE`)
and indexes.

## Setup

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app (creates guildboard.db automatically on first run, with demo data)
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

### Demo logins (seeded automatically)

| Role       | Email                        | Password    |
|------------|-------------------------------|-------------|
| Client     | aarav.client@example.com      | password123 |
| Freelancer | priya.dev@example.com         | password123 |
| Freelancer | rohan.design@example.com      | password123 |
| Freelancer | sneha.writer@example.com      | password123 |

### Resetting the database

Delete `guildboard.db` and restart the app — it will be recreated and reseeded.

```bash
rm guildboard.db   # Windows: del guildboard.db
python app.py
```

## Project structure

```
freelancer_marketplace/
├── app.py                    # Flask app: routes, auth, business logic
├── schema.sql                 # Table definitions, constraints, indexes
├── requirements.txt
├── guildboard.db               # Created automatically on first run
├── templates/
│   ├── base.html               # Layout, nav, flash messages, footer
│   ├── index.html              # Landing page
│   ├── login.html / register.html
│   ├── browse_jobs.html        # Job board with filters
│   ├── job_detail.html         # Job page + proposals + accept/complete/review
│   ├── post_job.html           # New job form (client only)
│   ├── dashboard_client.html / dashboard_freelancer.html
│   ├── profile.html / edit_profile.html
│   └── 404.html
└── static/
    ├── css/style.css           # Design system
    └── js/main.js               # Flash auto-dismiss, confirm dialogs
```

## Roadmap

- Messaging between client and freelancer on an accepted job
- File uploads for proposal attachments / portfolio samples
- Admin panel for moderating jobs and users
- Pagination on the job board as listings grow
- Move from SQLite to MySQL/PostgreSQL for multi-user production deployment
