# Group B — Patient Risk Portal (Flask)

A beginner-friendly starter implementation for the Group B responsibilities in the project guide:
- Staff login screen
- Patient clinical input form
- Flask backend routes and form processing
- Results page
- Optional connection to Group A's saved `model.joblib`

## 1. Run the project

Install Python 3.10 or newer. Open a terminal in this folder and run:

```bash
python -m venv venv
```

Activate the environment:

**Windows**
```bash
venv\Scripts\activate
```

**macOS/Linux**
```bash
source venv/bin/activate
```

Install packages and start the app:

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

Demo login:
- Username: `admin`
- Password: `admin123`

## 2. Connecting Group A's model

Ask Group A for:
1. Their final `model.joblib` file.
2. The exact input feature names and order used during training.
3. How they encoded medical history and any other text/category values.
4. Whether the model expects a pandas DataFrame with named columns or a numeric array.

Place `model.joblib` beside `app.py`, then update `FEATURE_ORDER` in `app.py` to match Group A's training order exactly. If their model requires a DataFrame or a different encoding, adjust `get_prediction()` to match their instructions.

Until the model is supplied, the app deliberately displays “Model not connected” instead of making up a risk score.

## 3. Important project limitations

- This is an academic demonstration, not a medical device or clinical decision tool.
- Use fictional/sample data only. Do not enter real patient information.
- The login is a simple classroom demo, not production-grade authentication.
- Before any public deployment, replace the secret key, disable debug mode, add proper authentication and security protections, and obtain approval for handling any personal/health data.
- The displayed model confidence (if available) is not necessarily a calibrated medical risk probability.
