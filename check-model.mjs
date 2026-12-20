// Compare browser predictions with twelve predictions saved by scikit-learn during export.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { predict } from "./docs/estimator.mjs";
const model = JSON.parse(readFileSync(new URL("./docs/model.json", import.meta.url), "utf8"));
for (const check of model.checks) {
  assert.ok(Math.abs(predict(model, check.input) - check.prediction) < 1e-9);
}
for (const humidity of [45,98]) {
  console.log("Humidity", humidity, "visibility", predict(model,[70,humidity,10,270,30.1]).toFixed(2), "miles");
}
assert.throws(()=>predict(model,[70,-1,10,270,30.1]));
console.log("Browser inference matches all 12 scikit-learn predictions.");
