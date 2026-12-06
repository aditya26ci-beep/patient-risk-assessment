
from pathlib import Path
import sqlite3
import json
from datetime import datetime
import secrets

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, abort
)

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "patients.db"

DEMO_USERNAME = "admin"
DEMO_PASSWORD = "admin123"


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT UNIQUE,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL,
                details TEXT NOT NULL,
                prediction TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
            )
        """)


initialize_database()


def login_required():
    return session.get("logged_in", False)


@app.route("/")
def home():
    if not login_required():
        return redirect(url_for("login"))

    return redirect(url_for("directory"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username == DEMO_USERNAME and password == DEMO_PASSWORD:
            session["logged_in"] = True
            session["username"] = username
            return redirect(url_for("directory"))

        flash("Incorrect username or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/directory")
def directory():
    if not login_required():
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()

    with get_db() as db:
        if search:
            patients = db.execute("""
                SELECT p.*,
                (SELECT COUNT(*) FROM assessments a
                 WHERE a.patient_id = p.patient_id) AS assessment_count
                FROM patients p
                WHERE p.name LIKE ? OR p.patient_id LIKE ?
                ORDER BY p.id DESC
            """, (f"%{search}%", f"%{search}%")).fetchall()
        else:
            patients = db.execute("""
                SELECT p.*,
                (SELECT COUNT(*) FROM assessments a
                 WHERE a.patient_id = p.patient_id) AS assessment_count
                FROM patients p
                ORDER BY p.id DESC
            """).fetchall()

    return render_template(
        "directory.html",
        patients=patients,
        search=search
    )


@app.route("/patient", methods=["GET", "POST"])
def patient_form():
    if not login_required():
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()

            if not name:
                raise ValueError("Patient name is required.")

            patient = {
                "age": int(request.form["age"]),
                "sex": int(request.form["sex"]),
                "cp": int(request.form["cp"]),
                "trestbps": float(request.form["trestbps"]),
                "chol": float(request.form["chol"]),
                "fbs": int(request.form["fbs"]),
                "thalach": float(request.form["thalach"]),
                "exang": int(request.form["exang"]),
                "patient_history": request.form.get(
                    "patient_history", "No"
                ).strip()
            }

            if not 0 <= patient["age"] <= 120:
                raise ValueError("Invalid age.")

            numeric_values = [
                value for key, value in patient.items()
                if key != "patient_history"
            ]

            if any(value < 0 for value in numeric_values):
                raise ValueError("Measurements cannot be negative.")

            if patient["sex"] not in (0, 1):
                raise ValueError("Invalid sex.")

            if patient["cp"] not in (0, 1, 2, 3):
                raise ValueError("Invalid chest pain type.")

            if patient["fbs"] not in (0, 1):
                raise ValueError("Invalid fasting blood sugar.")

            if patient["exang"] not in (0, 1):
                raise ValueError("Invalid exercise chest pain.")

            if patient["patient_history"] not in ("Yes", "No"):
                raise ValueError("Please select Yes or No for patient history.")

        except (KeyError, ValueError, TypeError):
            flash("Please enter valid values in all fields.")
            return render_template("patient_form.html")

        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        prediction = {
            "available": False,
            "message": "AI model not connected yet. Waiting for Group A's trained model.",
            "label": None,
            "percentage": None,
            "explanation": "No AI prediction has been generated."
        }

        with get_db() as db:
            cursor = db.execute(
                "INSERT INTO patients (name, created_at) VALUES (?, ?)",
                (name, now)
            )

            new_id = cursor.lastrowid
            patient_id = f"PT-{datetime.now():%Y%m%d}-{new_id:04d}"

            db.execute(
                "UPDATE patients SET patient_id = ? WHERE id = ?",
                (patient_id, new_id)
            )

            db.execute("""
                INSERT INTO assessments
                (patient_id, details, prediction, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                patient_id,
                json.dumps(patient),
                json.dumps(prediction),
                now
            ))

        return redirect(url_for(
            "patient_detail",
            patient_id=patient_id
        ))

    return render_template("patient_form.html")


@app.route("/patient/<patient_id>")
def patient_detail(patient_id):
    if not login_required():
        return redirect(url_for("login"))

    with get_db() as db:
        patient = db.execute(
            "SELECT * FROM patients WHERE patient_id = ?",
            (patient_id,)
        ).fetchone()

        if patient is None:
            abort(404)

        assessments = db.execute("""
            SELECT * FROM assessments
            WHERE patient_id = ?
            ORDER BY id DESC
        """, (patient_id,)).fetchall()

    records = []

    for item in assessments:
        records.append({
            "details": json.loads(item["details"]),
            "prediction": json.loads(item["prediction"]),
            "created_at": item["created_at"]
        })

    return render_template(
        "patient_detail.html",
        patient=patient,
        records=records
    )


@app.route("/clear-history", methods=["POST"])
def clear_history():
    if not login_required():
        return redirect(url_for("login"))

    if request.form.get("confirm") != "YES":
        flash("History deletion was not confirmed.")
        return redirect(url_for("directory"))

    with get_db() as db:
        db.execute("DELETE FROM assessments")
        db.execute("DELETE FROM patients")
        db.execute("DELETE FROM sqlite_sequence WHERE name = 'patients'")

    flash("All patient records and assessment history have been cleared.")

    return redirect(url_for("directory"))


if __name__ == "__main__":
    app.run(debug=False)
