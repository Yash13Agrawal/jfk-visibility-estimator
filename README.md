# JFK Airport Visibility Estimator

A personal machine learning project by Yash Agrawal.

[Open the interactive estimator](https://yash13agrawal.github.io/jfk-visibility-estimator/)

Estimate visibility in miles from five weather readings at New York's JFK Airport. A Python training script fits a random forest and exports its decision trees to JSON. The browser uses those trees to calculate estimates. An optional Flask server exposes the same model through a local API.

## Run locally

From this directory, start a static server (Python 3, standard library):

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Open <http://127.0.0.1:8765/>. The trained model is included. Try **Drier air**, then **Humid air**. Both set the temperature to 70 °F, the wind to 10 mph from 270°, and the sea-level pressure to 30.10 inHg. Raising humidity from 45% to 98% changes this model's estimate from **10.00 to 4.75 miles**. This illustrates a pattern learned from historical weather. Other combinations can give different results.

## Run the local prediction API

Use this option instead of the static server to enable the local prediction API. From this directory on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.\.venv\Scripts\python.exe serve.py --port 8765
```

Open <http://127.0.0.1:8765/> to use the estimator. Press Ctrl+C in the terminal to stop the server.

- **POST /api/predict** accepts the five named inputs and returns `visibility_miles`.

```powershell
$readings = @{DRYBULBTEMPF=70; RelativeHumidity=98; WindSpeed=10; WindDirection=270; SeaLevelPressure=30.10}
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/api/predict -ContentType application/json -Body ($readings | ConvertTo-Json)
```

## How training and evaluation work

1. Read the weather observations from CSV and sort observations by time. The five predictors are dry-bulb temperature (°F), relative humidity (%), wind speed (mph), wind direction (degrees), and sea-level pressure (inHg). The target, `VISIBILITY`, is the observed distance.
2. Fit 32 decision trees on the earliest **60,066** observations. Splits within each tree group together weather conditions associated with similar visibility. Each leaf stores a mean training visibility.
3. For a new set of readings, follow the learned splits in each tree, then average the 32 predictions.
4. Evaluate on **15,017 later observations**, from November 2016 through July 2018. Average absolute error was **1.07 miles**. Always predicting the training mean gave **1.38 miles**. Test R² was **0.082**, so most variation in visibility on later dates remains unexplained.

Study use only. The estimator predicts visibility for supplied conditions. Use official weather observations and forecasts for aviation decisions.

## Reproduce the model

Retraining is optional. To reproduce the fitted model, supply the cleaned JFK observations in a CSV with the columns listed below. With Python 3.10 in a fresh virtual environment, replace the example path with the location of your CSV.

```powershell
python -m pip install -r requirements-train.txt
python train.py "C:\path\to\jfk_weather_cleaned.csv"
node check-model.mjs
```

Required columns are `DATE`, `DRYBULBTEMPF`, `RelativeHumidity`, `WindSpeed`, `WindDirection`, `SeaLevelPressure`, `VISIBILITY`. The training data covers January 2010 through July 2018. Compare the SHA-256 of your CSV with `datasetSha256` in `docs/model.json` to verify that you have the same data. The JavaScript check compares 12 browser predictions with the values from scikit-learn.

## Deploy the browser app

GitHub Pages can serve `docs/`. In the repository's **Settings → Pages**, select **Deploy from a branch**, choose **main** and **/docs**, then save. The static page loads the same JSON model used locally. The optional Flask API runs separately on your machine. [GitHub Pages publishing instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
