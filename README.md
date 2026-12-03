# RenewCast AI — Renewable Energy Forecasting System

## Dataset Sources (Kaggle — CC0 Public Domain)

| Dataset | URL | Schema |
|---|---|---|
| Solar Power Generation Data | https://www.kaggle.com/datasets/anikannal/solar-power-generation-data | DC_POWER, AC_POWER, IRRADIATION, AMBIENT_TEMPERATURE, MODULE_TEMPERATURE |
| Wind Power Forecasting | https://www.kaggle.com/datasets/theforcecoder/wind-power-forecasting | Wind Speed (m/s), Active Power (kW), Pressure (hPa), Temperature (°C) |

The `generate_dataset.py` script replicates the **exact column names, units, and statistical distributions** of these Kaggle datasets using physics-based formulas (NOCT model for solar, IEC 61400 turbine power curve for wind).

## ML Setup

- **Algorithm:** Random Forest Regressor (scikit-learn)  
- **Split:** 70% training / 30% testing (`train_test_split`, `random_state=42`, `shuffle=True`)  
- **Solar features (14):** IRRADIATION, AMBIENT_TEMPERATURE, MODULE_TEMPERATURE, cloud_cover, humidity, hour, month, is_daytime, clear_sky_index, temp_factor, hour_sin, hour_cos, month_sin, month_cos  
- **Wind features (16):** Wind Speed, wind_speed_squared, wind_speed_cubed, Temperature, Humidity, Pressure, air_density, wind_power_density, hour, month, hour_sin, hour_cos, month_sin, month_cos, wind_dir_sin, wind_dir_cos  
- **Metrics reported:** R², MAE (kW), RMSE (kW) — for both train and test sets

## Features (5 Tab-Switchable Modes)

1. **Single City Forecast** — Real-time solar + wind prediction for any city  
2. **City Comparison** — Compare two cities side-by-side (winner per metric)  
3. **Household Calculator** — Select appliances + number of houses → coverage %  
4. **Industrial Calculator** — Industry type selector → CO₂ saved, ₹ savings/day  
5. **Dataset & ML Metrics** — Shows Kaggle sources, train/test split, hyperparameters, feature list

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate datasets (10,000 rows each, 70/30 split)
cd backend
python generate_dataset.py

# 3. Train ML models
python model_trainer.py

# 4. Start server
python app.py
# → Open http://127.0.0.1:5000
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/predict | Single city forecast |
| POST | /api/compare | Two-city comparison |
| POST | /api/household | Household energy calculator |
| POST | /api/industrial | Industrial energy calculator |
| GET | /api/dataset/info | Dataset & model metadata |

## Team
- B. Vaishnavi  
- C. Spandana Reddy  
- Bhanusri Ch  

**Guide:** Dr. D.V. Lalitha Parameswari
