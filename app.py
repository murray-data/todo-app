import os
from functools import wraps
from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-fallback-secret")

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]


def get_supabase(access_token: str | None = None) -> Client:
    client = create_client(SUPABASE_URL, SUPABASE_KEY)
    if access_token:
        client.postgrest.auth(access_token)
    return client


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        access_token = session.get("access_token")
        user_id = session.get("user_id")
        if not access_token or not user_id:
            return redirect(url_for("auth"))

        # Refresh session if needed
        refresh_token = session.get("refresh_token")
        auth_client = get_supabase()
        try:
            refreshed = auth_client.auth.refresh_session(refresh_token)
            if refreshed.session:
                session["access_token"] = refreshed.session.access_token
                session["refresh_token"] = refreshed.session.refresh_token
                access_token = refreshed.session.access_token
        except Exception:
            pass

        g.user_id = user_id
        g.user_email = session.get("user_email", "")
        g.db = get_supabase(access_token)
        return view(*args, **kwargs)

    return wrapped_view


@app.route("/")
def index():
    if session.get("access_token") and session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("auth"))


@app.route("/auth", methods=["GET", "POST"])
def auth():
    if request.method == "POST":
        mode = request.form.get("mode", "login")
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("auth.html", mode=mode)

        client = get_supabase()
        try:
            if mode == "signup":
                res = client.auth.sign_up({"email": email, "password": password})
                if res.session:
                    session["access_token"] = res.session.access_token
                    session["refresh_token"] = res.session.refresh_token
                    session["user_id"] = res.user.id
                    session["user_email"] = res.user.email
                    flash("Account created! Welcome to your To-Do app.", "success")
                    return redirect(url_for("dashboard"))
                flash("Account created. Check your email or log in.", "success")
                return redirect(url_for("auth"))

            res = client.auth.sign_in_with_password({"email": email, "password": password})
            if not res.session or not res.user:
                flash("Invalid credentials.", "error")
                return render_template("auth.html", mode="login")

            session["access_token"] = res.session.access_token
            session["refresh_token"] = res.session.refresh_token
            session["user_id"] = res.user.id
            session["user_email"] = res.user.email
            return redirect(url_for("dashboard"))
        except Exception as exc:
            flash(f"Authentication failed: {exc}", "error")
            return render_template("auth.html", mode=mode)

    mode = request.args.get("mode", "login")
    return render_template("auth.html", mode=mode)



@app.route("/logout", methods=["POST"])
def logout():
    access_token = session.get("access_token")
    if access_token:
        try:
            client = get_supabase(access_token)
            client.auth.sign_out()
        except Exception:
            pass
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth"))


@app.route("/dashboard")
@login_required
def dashboard():
    selected_list_id = request.args.get("list_id")

    lists_res = (
        g.db.table("lists")
        .select("*")
        .eq("user_id", g.user_id)
        .order("created_at", desc=False)
        .execute()
    )
    lists = lists_res.data or []

    active_list = None
    if lists:
        if selected_list_id:
            active_list = next((lst for lst in lists if lst["id"] == selected_list_id), lists[0])
        else:
            active_list = lists[0]

    items = []
    if active_list:
        items_res = (
            g.db.table("items")
            .select("*")
            .eq("list_id", active_list["id"])
            .eq("user_id", g.user_id)
            .order("created_at", desc=False)
            .execute()
        )
        items = items_res.data or []

    return render_template(
        "dashboard.html",
        email=g.user_email,
        lists=lists,
        active_list=active_list,
        items=items,
    )


@app.route("/lists", methods=["POST"])
@login_required
def create_list():
    title = request.form.get("title", "").strip()
    if not title:
        flash("List title cannot be empty.", "error")
        return redirect(url_for("dashboard"))

    res = g.db.table("lists").insert({"title": title, "user_id": g.user_id}).execute()
    created_id = res.data[0]["id"] if res.data else None
    flash("List created.", "success")
    return redirect(url_for("dashboard", list_id=created_id))


@app.route("/lists/<list_id>/delete", methods=["POST"])
@login_required
def delete_list(list_id):
    g.db.table("lists").delete().eq("id", list_id).eq("user_id", g.user_id).execute()
    flash("List deleted.", "success")
    return redirect(url_for("dashboard"))


@app.route("/lists/<list_id>/items", methods=["POST"])
@login_required
def create_item(list_id):
    title = request.form.get("title", "").strip()
    if not title:
        flash("Item text cannot be empty.", "error")
        return redirect(url_for("dashboard", list_id=list_id))

    g.db.table("items").insert(
        {"list_id": list_id, "user_id": g.user_id, "title": title, "is_done": False}
    ).execute()
    return redirect(url_for("dashboard", list_id=list_id))


@app.route("/items/<item_id>/toggle", methods=["POST"])
@login_required
def toggle_item(item_id):
    list_id = request.form.get("list_id")
    current_done = request.form.get("is_done") == "true"

    g.db.table("items").update({"is_done": not current_done}).eq("id", item_id).eq(
        "user_id", g.user_id
    ).execute()
    return redirect(url_for("dashboard", list_id=list_id))


@app.route("/items/<item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id):
    list_id = request.form.get("list_id")
    g.db.table("items").delete().eq("id", item_id).eq("user_id", g.user_id).execute()
    return redirect(url_for("dashboard", list_id=list_id))


if __name__ == "__main__":
    app.run(debug=True)
