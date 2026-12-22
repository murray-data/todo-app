# To-Do List Web App

A multi-user To-Do List web application built with **Flask**, **Supabase** (PostgreSQL + Auth), and **Render**.

## What Was Built
- User authentication (sign up, log in, log out) backed by Supabase Auth.
- Create and delete personal to-do lists.
- Add, toggle done/open, and delete items inside each list.
- Server-side persistence with Row Level Security (RLS) so users only access their own data.

## Tech Stack & Hosting
- **Backend / Templates:** Flask, Jinja2, Gunicorn
- **Database & Auth:** Supabase (PostgreSQL + Auth)
- **Hosting:** Render (public HTTPS web service)

## Local Setup
1. Create and activate a virtual environment:
   - Windows (PowerShell): `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
2. Install dependencies: `pip install -r requirements.txt`
3. Create a `.env` file from `.env.example` and set:
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
   - `FLASK_SECRET_KEY`
4. Run the SQL schema and `GRANT` statements in Supabase SQL Editor.
5. Start the app: `python app.py` (or `gunicorn app:app`).

## Known Issues
- Uses form-based full-page reloads rather than optimistic client-side updates.
- Free-tier Render instances may spin down after inactivity, causing a brief cold-start delay on the first request.
