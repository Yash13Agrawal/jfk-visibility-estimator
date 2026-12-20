"""Local Flask entry point for the JFK demo; optionally mount the course project's form."""
import argparse
import json
import math
import struct
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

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


def create_app(course=None):
    app = Flask(__name__, static_folder=None,
                template_folder=str(course / "templates") if course else None)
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

    if course:
        def course_form(context=""):
            html = render_template("index.html", context=context)
            # The upstream numeric fields default to integer steps despite decimal pressure.
            return html.replace('type="number"', 'type="number" step="any" required')

        @app.get("/course")
        def original_form():
            return course_form()

        @app.get("/static/css/index_style.css")
        def course_styles():
            return send_from_directory(course / "static" / "css", "index_style.css")

        @app.post("/predict")
        def course_prediction():
            data = {key: request.form.get(key.lower()) for key in model["features"]}
            try:
                result = estimate(model, data)
                return course_form(f"{result:.2f} miles")
            except ValueError as error:
                return course_form(str(error)), 400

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
    parser.add_argument("--course", type=Path, help="Original Climate-Visibility checkout")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    course = args.course.resolve() if args.course else None
    if course and not (course / "templates" / "index.html").is_file():
        parser.error("The course directory must contain templates/index.html")
    create_app(course).run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)
