import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template
from database.db import init_db
from routes.auth_routes import auth_bp
from routes.event_routes import events_bp
from routes.ticket_routes import tickets_bp
from routes.attendance_routes import attendance_bp

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "campus-ticketing-secret-2024")

# Ensure qr_codes dir exists
os.makedirs(os.path.join(app.root_path, "static", "qr_codes"), exist_ok=True)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(events_bp)
app.register_blueprint(tickets_bp)
app.register_blueprint(attendance_bp)


@app.route("/")
def home():
    return render_template("home.html")


# Initialize DB on startup
with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)
