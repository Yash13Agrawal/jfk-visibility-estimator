"""Serve the JFK visibility estimator and its local prediction API."""
import argparse
import json
import math
import struct
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

DOCS = Path(__file__).resolve().parent / "docs"


def estimate(model, readings):
    values = []
    for name, (minimum, maximum) in zip(model["features"], model["bounds"]):
        try:
            raw = readings[name]
            if isinstance(raw, bool):
                raise ValueError
            value = float(raw)
            if not math.isfinite(value) or not minimum <= value <= maximum:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"{name} must be a number between {minimum} and {maximum}.") from None
        values.append(struct.unpack("f", struct.pack("f", value))[0])
    total = 0
    for tree in model["trees"]:
        node = tree[0]
        while len(node) > 1:
            feature, cutoff, left, right = node
            node = tree[left if values[feature] <= cutoff else right]
        total += node[0]
    return total / len(model["trees"])


def create_app():
    app = Flask(__name__, static_folder=None)
    model = json.loads((DOCS / "model.json").read_text(encoding="utf8"))
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024

    @app.get("/")
    def home():
        return send_from_directory(DOCS, "index.html")

    @app.post("/api/predict")
    def predict_api():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Send a JSON object containing the five weather readings."), 400
        try:
            return jsonify(visibility_miles=estimate(model, data))
        except ValueError as error:
            return jsonify(error=str(error)), 400

    @app.get("/<filename>")
    def assets(filename):
        if filename not in {"style.css", "app.mjs", "estimator.mjs", "model.json"}:
            abort(404)
        if filename.endswith(".mjs"):
            return send_from_directory(DOCS, filename, mimetype="text/javascript")
        return send_from_directory(DOCS, filename)

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    create_app().run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)
