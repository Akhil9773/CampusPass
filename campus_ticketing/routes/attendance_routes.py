import csv
import io
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, make_response
from database.db import get_db

attendance_bp = Blueprint("attendance", __name__)


@attendance_bp.route("/scan", methods=["GET", "POST"])
def scan():
    result = None
    if request.method == "POST":
        ticket_id = request.form.get("ticket_id", "").strip()
        if not ticket_id:
            flash("Please enter a ticket ID.", "warning")
            return render_template("scan.html", result=None)

        # Extract ticket UUID if QR data format
        if "TICKET:" in ticket_id:
            try:
                ticket_id = ticket_id.split("TICKET:")[1].split("|")[0]
            except Exception:
                pass

        db = get_db()
        ticket = db.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()

        if not ticket:
            result = {"valid": False, "message": "Invalid ticket. Not found in system."}
            db.close()
        elif ticket["is_used"]:
            result = {
                "valid": False,
                "message": f"Ticket already used at {ticket['check_in_time']}.",
            }
            db.close()
        else:
            check_in_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.execute(
                "UPDATE tickets SET is_used=1, check_in_time=? WHERE id=?",
                (check_in_time, ticket_id),
            )
            db.commit()
            event = db.execute(
                "SELECT * FROM events WHERE id=?", (ticket["event_id"],)
            ).fetchone()
            db.close()
            result = {
                "valid": True,
                "message": f"✅ Valid! Checked in {ticket['user_email']} for {event['title']} at {check_in_time}.",
            }

    return render_template("scan.html", result=result)


@attendance_bp.route("/attendance/<int:event_id>")
def view_attendance(event_id):
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if not event:
        flash("Event not found.", "danger")
        db.close()
        return redirect(url_for("events.list_events"))

    tickets = db.execute(
        "SELECT * FROM tickets WHERE event_id=? ORDER BY check_in_time DESC",
        (event_id,),
    ).fetchall()
    db.close()

    total = len(tickets)
    checked_in = sum(1 for t in tickets if t["is_used"])

    return render_template(
        "attendance.html",
        event=event,
        tickets=tickets,
        total=total,
        checked_in=checked_in,
    )


@attendance_bp.route("/attendance/<int:event_id>/export")
def export_attendance(event_id):
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    tickets = db.execute(
        "SELECT * FROM tickets WHERE event_id=?", (event_id,)
    ).fetchall()
    db.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Ticket ID", "User Email", "Checked In", "Check-in Time"])
    for t in tickets:
        writer.writerow([
            t["id"],
            t["user_email"],
            "Yes" if t["is_used"] else "No",
            t["check_in_time"] or "",
        ])

    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = f"attachment; filename=attendance_{event_id}.csv"
    response.headers["Content-Type"] = "text/csv"
    return response
