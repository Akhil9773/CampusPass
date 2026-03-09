from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database.db import get_db

events_bp = Blueprint("events", __name__)


@events_bp.route("/events")
def list_events():
    db = get_db()
    events = db.execute("SELECT * FROM events ORDER BY date ASC").fetchall()
    db.close()
    return render_template("events.html", events=events)


@events_bp.route("/events/create", methods=["GET", "POST"])
def create_event():
    if "user_email" not in session:
        flash("Please log in to create events.", "warning")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        date = request.form.get("date", "").strip()
        location = request.form.get("location", "").strip()
        description = request.form.get("description", "").strip()

        if not title or not date or not location:
            flash("Title, date, and location are required.", "danger")
            return render_template("create_event.html")

        db = get_db()
        db.execute(
            "INSERT INTO events (title, date, location, description) VALUES (?, ?, ?, ?)",
            (title, date, location, description),
        )
        db.commit()
        db.close()
        flash("Event created successfully!", "success")
        return redirect(url_for("events.list_events"))

    return render_template("create_event.html")
