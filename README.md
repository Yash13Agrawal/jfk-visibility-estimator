# JFK Airport Visibility Estimator

[Open the interactive estimator](https://yash13agrawal.github.io/jfk-visibility-estimator/)

Estimate visibility in miles from five weather readings at New York's JFK Airport. This educational project independently implements the regression task in [PW Skills' Climate-Visibility course repository](https://github.com/PWskills-DataScienceTeam/Climate-Visibility). A Python training script exports a random forest as JSON. The browser runs the trees locally. The optional Flask server also exposes a JSON API and can render the original course form from your own checkout.

## Run locally

From this directory, start a static server (Python 3, standard library):

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Open <http://127.0.0.1:8765/>. The trained model is included. Try **Drier air**, then **Humid air**. Both set the temperature to 70 °F, the wind to 10 mph from 270°, and the sea-level pressure to 30.10 inHg. Raising humidity from 45% to 98% changes this model's estimate from **10.00 to 4.75 miles**. This illustrates a pattern learned from historical weather. Other combinations can give different results.

## Run Flask and the course form

Use this option instead of the static server to enable the local prediction API. From this directory on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.\.venv\Scripts\python.exe serve.py --course "..\Climate-Visibility" --port 8765
```

If the course checkout is elsewhere, supply its path. Omit `--course` to run just the new interface and API. The Flask service binds to loopback. Stop it with Ctrl+C if you started it in a terminal.

- **/** opens the new estimator.
- **/course** opens the course project's HTML form when the course path is supplied. Its five fields post to **/predict**, which uses the local trained model and returns the result in the form.
- **POST /api/predict** accepts the five named inputs and returns `visibility_miles`.

```powershell
$readings = @{DRYBULBTEMPF=70; RelativeHumidity=98; WindSpeed=10; WindDirection=270; SeaLevelPressure=30.10}
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/api/predict -ContentType application/json -Body ($readings | ConvertTo-Json)
```

## How training and evaluation work

1. Read the course CSV and sort observations by time. The five predictors are dry-bulb temperature (°F), relative humidity (%), wind speed (mph), wind direction (degrees), and sea-level pressure (inHg). The target, `VISIBILITY`, is the observed distance.
2. Fit 32 decision trees on the earliest **60,066** observations. Splits within each tree group together weather conditions associated with similar visibility. Each leaf stores a mean training visibility.
3. For a new set of readings, follow the learned splits in each tree, then average the 32 predictions.
4. Evaluate on **15,017 later observations**, from November 2016 through July 2018. Average absolute error was **1.07 miles**. Always predicting the training mean gave **1.38 miles**. Test R² was **0.082**, so most variation in visibility on later dates remains unexplained. The historical course notebook reports a different evaluation on a random split.

Study use only. The estimator predicts visibility for supplied conditions. Use official weather observations and forecasts for aviation decisions.

## Reproduce the model

Tested with Python 3.10. From a fresh virtual environment:

```powershell
python -m pip install -r requirements-train.txt
python train.py "..\Climate-Visibility\notebooks\Data\jfk_weather_cleaned.csv"
node check-model.mjs
```

Use the dataset in your [course checkout](https://github.com/PWskills-DataScienceTeam/Climate-Visibility/tree/main/notebooks/Data). Model metadata records the CSV checksum, split date, sample counts and metrics. The JavaScript check compares its predictions with 12 scikit-learn outputs from the test set. Training data covers January 2010 through July 2018.

## Deploy the browser app

GitHub Pages can serve `docs/`. In the repository's **Settings → Pages**, select **Deploy from a branch**, choose **main** and **/docs**, then save. The static page loads the same JSON model used locally. The optional Flask API runs separately on your machine. [GitHub Pages publishing instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
