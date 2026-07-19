import os
import uuid

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

from models import db, User

# -----------------------------
# Load Environment Variables
# -----------------------------
load_dotenv()

# -----------------------------
# Flask App
# -----------------------------
app = Flask(__name__)

secret_key = os.getenv("SECRET_KEY")
if not secret_key:
    raise RuntimeError(
        "SECRET_KEY is not set. Add SECRET_KEY=some_long_random_string to your .env file."
    )
app.config["SECRET_KEY"] = secret_key

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")
os.makedirs(DB_DIR, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(DB_DIR, 'app.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# -----------------------------
# Database
# -----------------------------
db.init_app(app)

# -----------------------------
# Login Manager
# -----------------------------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access that page."
login_manager.login_message_category = "error"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# -----------------------------
# Socket.IO
# -----------------------------
socketio = SocketIO(app, cors_allowed_origins="*")

# Tracks which room each connected socket is in, so we can clean up on disconnect.
# { sid: room }
socket_rooms = {}


# =========================================================
# Home
# =========================================================
@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("meeting"))
    return redirect(url_for("login"))


# =========================================================
# Register
# =========================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("meeting"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not full_name or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return redirect(url_for("register"))

        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("An account with that email already exists.", "error")
            return redirect(url_for("register"))

        hashed = generate_password_hash(password)
        user = User(full_name=full_name, email=email, password=hashed)

        db.session.add(user)
        db.session.commit()

        flash("Registration successful. You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# =========================================================
# Login
# =========================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("meeting"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("meeting"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# =========================================================
# Logout
# =========================================================
@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# =========================================================
# Meeting Room
# =========================================================
@app.route("/meeting")
@login_required
def meeting():
    room = str(uuid.uuid4())[:8]
    return render_template("meeting.html", room=room)


# =========================================================
# Socket.IO: Signaling
# =========================================================

@socketio.on("join-room")
def handle_join_room(data):
    room = data["room"]
    join_room(room)
    socket_rooms[request.sid] = room

    emit("user-connected", room=room, include_self=False)


@socketio.on("offer")
def handle_offer(data):
    emit("offer", data, room=data["room"], include_self=False)


@socketio.on("answer")
def handle_answer(data):
    emit("answer", data, room=data["room"], include_self=False)


@socketio.on("ice-candidate")
def handle_ice_candidate(data):
    emit("ice-candidate", data, room=data["room"], include_self=False)


@socketio.on("disconnect")
def handle_disconnect():
    room = socket_rooms.pop(request.sid, None)
    if room:
        leave_room(room)
        emit("user-disconnected", room=room, include_self=False)


# =========================================================
# Create Database Tables
# =========================================================
with app.app_context():
    db.create_all()


# =========================================================
# Run
# =========================================================
if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    socketio.run(app, debug=debug_mode)
