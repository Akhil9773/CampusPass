import os
import uuid
import cv2
import numpy as np
from PIL import Image
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from database.db import get_db

tickets_bp = Blueprint("tickets", __name__)


def generate_qr(data: str, output_path: str, scale: int = 10):
    """Generate QR code image using OpenCV and save to output_path."""
    encoder = cv2.QRCodeEncoder_create()
    qr_matrix = encoder.encode(data)  # Returns numpy array of 0/255 values

    # Scale up for readability
    h, w = qr_matrix.shape
    scaled = np.kron(qr_matrix, np.ones((scale, scale), dtype=np.uint8))

    # Add white border (quiet zone)
    border = scale * 4
    final = np.full(
        (scaled.shape[0] + border * 2, scaled.shape[1] + border * 2),
        255,
        dtype=np.uint8,
    )
    final[border:border + scaled.shape[0], border:border + scaled.shape[1]] = scaled

    cv2.imwrite(output_path, final)


@tickets_bp.route("/tickets/book/<int:event_id>", methods=["GET", "POST"])
def book_ticket(event_id):
    if "user_email" not in session:
        flash("Please log in to book tickets.", "warning")
        return redirect(url_for("auth.login"))

    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()

    if not event:
        flash("Event not found.", "danger")
        db.close()
        return redirect(url_for("events.list_events"))

    existing = db.execute(
        "SELECT * FROM tickets WHERE event_id=? AND user_email=?",
        (event_id, session["user_email"]),
    ).fetchone()

    if existing:
        db.close()
        flash("You already have a ticket for this event.", "warning")
        return redirect(url_for("events.list_events"))

    ticket_id = str(uuid.uuid4())
    user_email = session["user_email"]

    db.execute(
        "INSERT INTO tickets (id, event_id, user_email) VALUES (?, ?, ?)",
        (ticket_id, event_id, user_email),
    )
    db.commit()
    db.close()

    qr_dir = os.path.join(current_app.root_path, "static", "qr_codes")
    os.makedirs(qr_dir, exist_ok=True)

    qr_data = f"TICKET:{ticket_id}|EVENT:{event_id}|USER:{user_email}"
    qr_path = os.path.join(qr_dir, f"{ticket_id}.png")
    generate_qr(qr_data, qr_path)

    return render_template(
        "ticket_success.html",
        ticket_id=ticket_id,
        event=event,
        qr_filename=f"{ticket_id}.png",
    )
