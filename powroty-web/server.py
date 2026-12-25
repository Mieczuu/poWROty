import os
import math
from pathlib import Path
import requests
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
PUBLIC = ROOT / "public"
app = Flask(__name__, static_folder=None)

@app.post("/api/trasa")
def route():
    key = os.getenv("ORS_API_KEY")
    if not key:
        return jsonify(error={"message": "Brak ORS_API_KEY w pliku .env."}), 503
    data = request.get_json(silent=True) or {}
    coords = data.get("coordinates")
    valid = isinstance(coords, list) and len(coords) == 2
    if valid:
        for point in coords:
            if not isinstance(point, list) or len(point) != 2:
                valid = False
                break
            if not all(type(n) in (int, float) and math.isfinite(n) for n in point):
                valid = False
                break
            if not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90):
                valid = False
                break
    if not valid:
        return jsonify(error={"message": "Podaj dwa punkty [dlugosc, szerokosc]."}), 400
    try:
        result = requests.post(
            "https://api.openrouteservice.org/v2/directions/foot-walking/geojson",
            headers={"Authorization": key},
            json={"coordinates": coords, "instructions": False},
            timeout=30,
        )
        try:
            payload = result.json()
        except ValueError:
            return jsonify(error={"message": "Nieprawidlowa odpowiedz uslugi trasowania."}), 502
        return jsonify(payload), result.status_code
    except requests.RequestException:
        return jsonify(error={"message": "Nie mozna polaczyc sie z usluga trasowania."}), 502

@app.get("/")
def index():
    return send_from_directory(PUBLIC, "index.html")

@app.get("/<path:filename>")
def assets(filename):
    if any(part.startswith(".") for part in Path(filename).parts):
        return "Not found", 404
    return send_from_directory(PUBLIC, filename)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
