import { predict } from "./estimator.mjs";
const form = document.querySelector("#readings");
const status = document.querySelector("#status");
const names = {
  DRYBULBTEMPF: "Air temperature (°F)", RelativeHumidity: "Relative humidity (%)",
  WindSpeed: "Wind speed (mph)", WindDirection: "Wind direction (°)", SeaLevelPressure: "Sea-level pressure (inHg)"
};
const presets = {dry: [70,45,10,270,30.10], humid: [70,98,10,270,30.10]};
try {
  const response = await fetch("./model.json");
  if (!response.ok) throw new Error("Model unavailable");
  const model = await response.json();
  const inputs = model.features.map((feature, i) => {
    const label = document.createElement("label");
    label.textContent = names[feature];
    const input = document.createElement("input");
    const [min,max] = model.bounds[i];
    Object.assign(input,{type:"number",name:feature,min:String(min),max:String(max),step:"any",required:true});
    const hint = document.createElement("small");
    hint.textContent = min + " to " + max;
    label.append(input,hint);
    document.querySelector("#fields").append(label);
    return input;
  });
  function calculate() {
    const estimate = predict(model,inputs.map(input => input.valueAsNumber));
    document.querySelector("#estimate").textContent = estimate.toFixed(1);
    document.querySelector(".scale").style.setProperty("--fraction", 100 * estimate / 14 + "%");
    status.textContent = "Estimate for the readings shown.";
  }
  function setPreset(values) {
    inputs.forEach((input,i)=>{input.value=values[i]});
    calculate();
  }
  Object.entries(presets).forEach(([id,values])=>{
    const button = document.getElementById(id);
    button.disabled = false;
    button.addEventListener("click",()=>setPreset(values));
  });
  document.querySelector("#calculate").disabled = false;
  form.addEventListener("submit",event=>{event.preventDefault();calculate()});
  form.addEventListener("input",()=>{
    document.querySelector("#estimate").textContent = "—";
    document.querySelector(".scale").style.setProperty("--fraction","0%");
    status.textContent = "Select Estimate visibility for the updated readings.";
  });
  const m = model.metrics;
  document.querySelector("#metrics").textContent = "Trained on " + m.training.toLocaleString("en-US")
    + " earlier observations and tested on the next " + m.testing.toLocaleString("en-US")
    + ". Mean absolute error: " + m.mae.toFixed(2) + " miles. Predicting the training average every time gave an error of "
    + m.baselineMae.toFixed(2) + " miles. Test R²: " + m.r2.toFixed(2) + ".";
  setPreset(presets.dry);
} catch (error) {
  status.textContent = "The model could not load. Open this page through its local server or published website and reload.";
}
