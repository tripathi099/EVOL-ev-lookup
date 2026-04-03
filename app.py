from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import joblib
import pandas as pd

try:
    from dotenv import load_dotenv  # type: ignore
except Exception:  # pragma: no cover
    load_dotenv = None

try:
    import google.generativeai as genai  # type: ignore
except Exception:  # pragma: no cover
    genai = None

APP_DIR = Path(__file__).resolve().parent

if load_dotenv is not None:
    load_dotenv(APP_DIR / ".env")

app = Flask(__name__)
CORS(app)


def load_dataset() -> pd.DataFrame:
    dataset_path = APP_DIR / "static" / "data" / "electric_vehicle_dataset.csv"
    try:
        return pd.read_csv(dataset_path)
    except Exception:
        return pd.DataFrame()


def load_joblib(path: Path):
    try:
        return joblib.load(path)
    except Exception:
        return None


_df: pd.DataFrame | None = None
_county_city_mapping: dict[str, list[str]] | None = None

_ml_model = None
_scaler = None
_label_encoders = None


def get_dataset() -> pd.DataFrame:
    global _df
    if _df is None:
        _df = load_dataset()
        if not _df.empty and {"County", "City"}.issubset(_df.columns):
            _df = _df.dropna(subset=["County", "City"])
    return _df


def get_county_city_mapping() -> dict[str, list[str]]:
    global _county_city_mapping
    if _county_city_mapping is not None:
        return _county_city_mapping

    df = get_dataset()
    if df.empty or not {"County", "City"}.issubset(df.columns):
        _county_city_mapping = {}
        return _county_city_mapping

    _county_city_mapping = df.groupby("County")["City"].apply(lambda x: list(x.unique())).to_dict()
    return _county_city_mapping


def get_prediction_artifacts():
    global _ml_model, _scaler, _label_encoders

    if _ml_model is None:
        _ml_model = load_joblib(APP_DIR / "static" / "model" / "ev_registration_model.pkl")
    if _scaler is None:
        _scaler = load_joblib(APP_DIR / "static" / "model" / "scaler.pkl")
    if _label_encoders is None:
        _label_encoders = load_joblib(APP_DIR / "static" / "model" / "label_encoders.pkl")

    return _ml_model, _scaler, _label_encoders


_gemini_model = None
_gemini_api_key = None


def get_gemini_model():
    """
    Lazy-initialize Gemini only when needed (serverless-friendly).
    Returns None if the dependency/key is missing or init fails.
    """
    global _gemini_api_key, _gemini_model

    api_key = os.getenv("GEMINI_API_KEY")
    if genai is None or not api_key:
        return None

    if _gemini_model is not None and _gemini_api_key == api_key:
        return _gemini_model

    try:
        genai.configure(api_key=api_key)
        _gemini_model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            generation_config={
                "temperature": 1,
                "top_p": 0.95,
                "top_k": 64,
                "max_output_tokens": 8192,
                "response_mime_type": "text/plain",
            },
        )
        _gemini_api_key = api_key
        return _gemini_model
    except Exception:
        return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/dataset_overview")
def dataset_overview():
    return render_template("dataset_overview.html")


@app.route("/interactive_map")
def interactive_map():
    return render_template("interactive_map.html", google_maps_api_key=os.getenv("GOOGLE_MAPS_API_KEY"))


@app.route("/search_engine")
def search_engine():
    return render_template("search_engine.html")


@app.route("/documentation")
def documentation():
    return render_template("documentation.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/predict", methods=["GET", "POST"])
def predict():
    county_city_mapping = get_county_city_mapping()
    counties = sorted(county_city_mapping.keys())

    if request.method == "POST":
        try:
            model_year = int(request.form.get("model_year", 0))
            city = request.form.get("city", "").strip()
            county = request.form.get("county", "").strip()
            ev_type = request.form.get("ev_type", "").strip()

            if not city or not county:
                raise ValueError("City and County cannot be empty.")
            if model_year < 1990 or model_year > 2100:
                raise ValueError("Model Year must be between 1990 and 2100.")

            input_data = {
                "Model Year": model_year,
                "City": city,
                "County": county,
                "Electric Vehicle Type": ev_type,
            }

            prediction = make_prediction(input_data)

            return render_template(
                "predict.html",
                counties=counties,
                prediction=prediction,
                input_data=input_data,
            )
        except Exception as e:
            return render_template(
                "predict.html",
                counties=counties,
                error=str(e),
                input_data=request.form,
            )

    return render_template("predict.html", counties=counties)


@app.route("/get_cities", methods=["GET"])
def get_cities():
    county = request.args.get("county", "").strip()
    if not county:
        return jsonify({"cities": []})

    county_city_mapping = get_county_city_mapping()
    cities = sorted(set(county_city_mapping.get(county, [])))
    return jsonify({"cities": cities})


@app.route("/search", methods=["POST"])
def search():
    try:
        payload = request.get_json(silent=True) or {}
        user_query = str(payload.get("query", "")).lower()

        if not user_query.strip():
            return jsonify({"result": "Please enter a valid query."})

        dataset_response = query_dataset(user_query)
        if dataset_response:
            return jsonify({"result": dataset_response})

        gemini_model = get_gemini_model()
        if gemini_model is None:
            return jsonify(
                {
                    "result": (
                        "I couldn't answer that from the dataset, and Gemini is not configured. "
                        "Set `GEMINI_API_KEY` to enable AI-powered answers."
                    )
                }
            )

        chat_session = gemini_model.start_chat(history=[])
        response = chat_session.send_message(user_query)
        ai_response = getattr(response, "text", "") or ""

        formatted_response = format_response(ai_response)
        return jsonify({"result": formatted_response})
    except Exception as e:
        return jsonify({"result": f"An error occurred: {str(e)}"})


@app.route("/get_map_data", methods=["POST"])
def get_map_data():
    try:
        df = get_dataset()
        if df.empty:
            return jsonify({"error": "Dataset is not available on the server."}), 500

        payload = request.get_json(silent=True) or {}
        data_type = payload.get("type", "registrations")

        if data_type == "registrations":
            data = df[
                [
                    "Make",
                    "Model",
                    "Electric Vehicle Type",
                    "Electric Range",
                    "Vehicle Location",
                    "County",
                    "City",
                    "Model Year",
                ]
            ].dropna()
        elif data_type == "longest_range":
            data = df.nlargest(10, "Electric Range")[
                ["Make", "Model", "Electric Range", "Vehicle Location", "County", "City", "Model Year"]
            ]
        elif data_type == "clean_energy":
            data = df[df["Clean Alternative Fuel Vehicle (CAFV) Eligibility"].str.contains("Eligible", na=False)][
                [
                    "Make",
                    "Model",
                    "Electric Vehicle Type",
                    "Electric Range",
                    "Vehicle Location",
                    "County",
                    "City",
                    "Model Year",
                ]
            ].dropna()
        elif data_type == "bev":
            data = df[df["Electric Vehicle Type"] == "Battery Electric Vehicle (BEV)"][
                ["Make", "Model", "Electric Range", "Vehicle Location", "County", "City", "Model Year"]
            ].dropna()
        elif data_type == "phev":
            data = df[df["Electric Vehicle Type"] == "Plug-in Hybrid Electric Vehicle (PHEV)"][
                ["Make", "Model", "Electric Range", "Vehicle Location", "County", "City", "Model Year"]
            ].dropna()
        else:
            return jsonify({"error": "Invalid data type"}), 400

        data = data.copy()
        data["coordinates"] = data["Vehicle Location"].apply(
            lambda x: list(map(float, x.replace("POINT (", "").replace(")", "").split()))
        )
        result = data.to_dict(orient="records")
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Failed to process map data: {str(e)}"}), 500


def query_dataset(query: str):
    df = get_dataset()
    if df.empty:
        return None

    if "top manufacturers" in query:
        manufacturers = df["Make"].value_counts().head(5)
        response = "<h3>Top EV Manufacturers:</h3><ul>"
        response += "".join([f"<li>{manufacturer}: {count} vehicles</li>" for manufacturer, count in manufacturers.items()])
        response += "</ul>"
        return response

    if "top counties" in query:
        counties = df["County"].value_counts().head(5)
        response = "<h3>Top Counties by EV Registrations:</h3><ul>"
        response += "".join([f"<li>{county}: {count} vehicles</li>" for county, count in counties.items()])
        response += "</ul>"
        return response

    if "top cities" in query:
        cities = df["City"].value_counts().head(5)
        response = "<h3>Top Cities by EV Registrations:</h3><ul>"
        response += "".join([f"<li>{city}: {count} vehicles</li>" for city, count in cities.items()])
        response += "</ul>"
        return response

    return None


def format_response(ai_response: str) -> str:
    lines = ai_response.split("\n")
    unique_lines = list(dict.fromkeys(lines))
    formatted = []

    for line in unique_lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("*"):
            formatted.append(f"<li>{line.lstrip('*').strip()}</li>")
        elif line.endswith(":"):
            formatted.append(f"<h3>{line}</h3>")
        else:
            formatted.append(f"<p>{line}</p>")

    return "<div>" + "".join(formatted) + "</div>"


def make_prediction(input_data):
    """
    Predict Electric Range using the trained model, scaler, and label encoders.
    """
    ml_model, scaler, label_encoders = get_prediction_artifacts()
    if ml_model is None or scaler is None or label_encoders is None:
        return (
            "Prediction error: model artifacts are not available. "
            "Ensure `static/model/ev_registration_model.pkl`, `scaler.pkl`, and `label_encoders.pkl` exist."
        )
    if get_dataset().empty:
        return "Prediction error: dataset is not available."

    try:
        # Must match training exactly:
        # X columns in model.py: ["County", "City", "Model Year", "Electric Vehicle Type"]
        county = input_data.get("County")
        city = input_data.get("City")
        model_year = input_data.get("Model Year")
        ev_type = input_data.get("Electric Vehicle Type")

        if not county or not city or model_year is None or not ev_type:
            raise ValueError("Missing required inputs for prediction.")

        try:
            county_encoded = label_encoders["County"].transform([county])[0]
        except Exception:
            raise ValueError(f"Unknown County: {county}")

        try:
            city_encoded = label_encoders["City"].transform([city])[0]
        except Exception:
            raise ValueError(f"Unknown City: {city}")

        try:
            ev_type_encoded = label_encoders["Electric Vehicle Type"].transform([ev_type])[0]
        except Exception:
            raise ValueError(f"Unknown Electric Vehicle Type: {ev_type}")

        X = [[county_encoded, city_encoded, int(model_year), ev_type_encoded]]
        X_scaled = scaler.transform(X)

        prediction = ml_model.predict(X_scaled)
        return round(float(prediction[0]))
    except Exception as e:
        return f"Prediction error: {str(e)}"


@app.route("/submit_feedback", methods=["POST"])
def submit_feedback():
    name = request.form.get("name")
    return render_template("thank_you.html", name=name)


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(debug=debug)
