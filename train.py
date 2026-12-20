"""Train the browser demo from the historical JFK CSV supplied on the command line."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score

FEATURES = ["DRYBULBTEMPF", "RelativeHumidity", "WindSpeed", "WindDirection", "SeaLevelPressure"]


def export_tree(estimator):
    tree = estimator.tree_
    # Each internal node stores feature index, cutoff, and child indices.
    # A leaf has just one element, the mean visibility of its training samples.
    return [
        [float(tree.value[i, 0, 0])] if left == right else
        [int(tree.feature[i]), float(tree.threshold[i]), int(left), int(right)]
        for i, (left, right) in enumerate(zip(tree.children_left, tree.children_right))
    ]


def train(csv_path, output):
    data = pd.read_csv(csv_path, usecols=["DATE", "VISIBILITY", *FEATURES])
    data["DATE"] = pd.to_datetime(data["DATE"], errors="coerce")
    for key in [*FEATURES, "VISIBILITY"]:
        data[key] = pd.to_numeric(data[key], errors="coerce")
    data = data.replace([np.inf, -np.inf], np.nan).dropna().sort_values("DATE")
    cutoff = data["DATE"].iloc[int(len(data) * 0.8)]
    training = data.loc[data.DATE < cutoff]
    test = data.loc[data.DATE >= cutoff]
    model = RandomForestRegressor(n_estimators=32, max_depth=9, min_samples_leaf=12,
                                  random_state=42, n_jobs=2)
    model.fit(training[FEATURES], training.VISIBILITY)
    predictions = model.predict(test[FEATURES])
    baseline = np.full(len(test), training.VISIBILITY.mean())
    report = {
        "observations": len(data), "training": len(training), "testing": len(test),
        "first": data.DATE.min().isoformat(), "last": data.DATE.max().isoformat(),
        "cutoff": cutoff.isoformat(), "r2": r2_score(test.VISIBILITY, predictions),
        "mae": mean_absolute_error(test.VISIBILITY, predictions),
        "baselineMae": mean_absolute_error(test.VISIBILITY, baseline),
    }
    checks = []
    for i in np.linspace(0, len(test)-1, 12, dtype=int):
        checks.append({"input": test[FEATURES].iloc[i].tolist(), "prediction": float(predictions[i])})
    artifact = {"version": 1, "features": FEATURES, "metrics": report,
                "datasetSha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
                "bounds": [[float(data[k].min()), float(data[k].max())] for k in FEATURES],
                "trees": [export_tree(tree) for tree in model.estimators_],
                "checks": checks}
    output.parent.mkdir(exist_ok=True, parents=True)
    temp = output.with_suffix(".tmp")
    temp.write_text(json.dumps(artifact, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    temp.replace(output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "docs" / "model.json")
    args = parser.parse_args()
    train(args.csv, args.output)
