
from pathlib import Path
import joblib

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model.joblib"

FEATURE_ORDER = [
    "age",
    "blood_pressure",
    "blood_sugar",
    "cholesterol",
    "bmi",
    "heart_rate",
    "medical_history"
]

DEMO_USERNAME = "admin"
DEMO_PASSWORD = "admin123"


def load_model():
    if not MODEL_PATH.exists():
        return None

    try:
        return joblib.load(MODEL_PATH)
    except Exception:
        app.logger.exception("Could not load model")
        return None


def get_prediction(patient):
    model = load_model()

    if model is None:
        return {
            "available": False,
            "message": "Group A's trained model is not connected yet."
        }

    try:
        row = [[patient[name] for name in FEATURE_ORDER]]

        predicted = model.predict(row)[0]

        probability = None

        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(row)[0]
            probability = float(max(probabilities)) * 100

        return {
            "available": True,
            "label": str(predicted),
            "percentage": round(probability, 1)
            if probability is not None else None,
            "message": "Academic prototype only. Not a medical diagnosis."
        }

    except Exception:
        app.logger.exception("Prediction failed")

        return {
            "available": False,
            "message": "Prediction failed. Please check the model with Group A."
        }


@app.route("/")
def home():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    return redirect(url_for("patient_form"))


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username == DEMO_USERNAME and password == DEMO_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("patient_form"))

        flash("Incorrect username or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/patient", methods=["GET", "POST"])
def patient_form():

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if request.method == "POST":

        try:
            patient = {
                "age": float(request.form["age"]),
                "blood_pressure": float(request.form["blood_pressure"]),
                "blood_sugar": float(request.form["blood_sugar"]),
                "cholesterol": float(request.form["cholesterol"]),
                "bmi": float(request.form["bmi"]),
                "heart_rate": float(request.form["heart_rate"]),
                "medical_history": 1 if request.form.get("medical_history") == "yes" else 0
            }

            if not (0 <= patient["age"] <= 120):
                raise ValueError("Invalid age")

            if any(patient[key] < 0 for key in [
                "blood_pressure",
                "blood_sugar",
                "cholesterol",
                "bmi",
                "heart_rate"
            ]):
                raise ValueError("Invalid measurements")

        except (KeyError, ValueError):
            flash("Please enter valid values in all fields.")
            return render_template("patient_form.html")

        prediction = get_prediction(patient)

        return render_template(
            "results.html",
            patient=patient,
            prediction=prediction
        )

    return render_template("patient_form.html")


if __name__ == "__main__":
    app.run(debug=True)
