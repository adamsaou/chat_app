from flask import Flask, render_template, request, redirect, session
from flask_session import Session
from flask_socketio import SocketIO, emit
from cs50 import SQL
from werkzeug.security import generate_password_hash, check_password_hash
from helpers import login_required

app = Flask(__name__)
app.config["SECRET_KEY"] = "secret!"
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
socketio = SocketIO(app)

# Initialize database
db = SQL("sqlite:///chat.db")

# Create tables if they don't exist
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    hash TEXT NOT NULL
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    text TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
)
""")

@app.route("/")
def index():
    return redirect("/register")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            return "Must provide username and password", 400

        # Check if user already exists
        rows = db.execute("SELECT * FROM users WHERE username = ?", username)
        if len(rows) > 0:
            return "Username already exists", 400

        # Hash password and store in DB
        hash_pw = generate_password_hash(password)
        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", username, hash_pw)

        return redirect("/login")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        # Lookup user in DB
        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            return "Invalid username or password", 400

        # Remember user in session
        session["user_id"] = rows[0]["id"]
        session["username"] = username

        return redirect("/chat")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/chat")
@login_required
def chat():
    messages = db.execute("""
        SELECT users.username, messages.text, messages.timestamp
        FROM messages
        JOIN users ON messages.user_id = users.id
        ORDER BY messages.timestamp ASC
    """)
    return render_template("chat.html", username=session["username"], messages=messages)

@socketio.on("send_message")
def handle_message(data):
    from datetime import datetime
    username = session.get("username")
    text = data["text"]

    # Get user id
    rows = db.execute("SELECT id FROM users WHERE username = ?", username)
    if not rows:
        return
    user_id = rows[0]["id"]

    # Save message in database
    db.execute("INSERT INTO messages (user_id, text) VALUES (?, ?)", user_id, text)

    # Broadcast to everyone
    emit("receive_message", {"user": username, "text": text, "timestamp": datetime.now().strftime("%H:%M")}, broadcast=True)

if __name__ == "__main__":
    socketio.run(app, debug=True)
