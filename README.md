# RASTA Full Web App — Educational Prototype
## Local run (Windows VS Code)
1. Extract ZIP and open folder in VS Code.
2. Terminal: `py -m venv .venv`
3. Activate: `.\.venv\Scriptsctivate`
4. Install: `pip install -r requirements.txt`
5. Run: `python app.py`
6. Browse: http://127.0.0.1:5000

## Admin demo credentials
Email: admin@rasta.demo
Password: AdminDemo123!
Change these before public deployment. Set environment variables `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`.

## Deploy publicly
Push code to GitHub, create a Render Web Service, build `pip install -r requirements.txt`, start `gunicorn app:app`. Set secret environment variables. SQLite may reset on ephemeral hosting; use a persistent disk or managed PostgreSQL. Hosting gives the app a public URL. This ZIP does not itself publish it.

## Data and limitations
Seeded bus coordinates, routes, alerts, occupancy and performance are exhibition demo/sample data, not official Karachi transit data or real GPS/traffic. GPS markers move slightly in-browser to demonstrate tracking. Route planner is a basic demo matcher. Public launch needs CSRF protection, rate limiting, stronger validation, persistent database, secret management, HTTPS and security review.
