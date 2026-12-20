export function predict(model, readings) {
  if (readings.length !== model.features.length || readings.some((value, index) =>
    !Number.isFinite(value) || value < model.bounds[index][0] || value > model.bounds[index][1]
  )) throw new RangeError("Enter a reading within the displayed range for every field.");
  const inputs = readings.map(Math.fround);
  let sum = 0;
  for (const tree of model.trees) {
    let node = tree[0];
    while (node.length > 1) {
      const [feature, cutoff, left, right] = node;
      node = tree[inputs[feature] <= cutoff ? left : right];
    }
    sum += node[0];
  }
  return sum / model.trees.length;
}
