"""
RenewCast AI — Flask Backend
Endpoints:
  POST /api/predict              → single-city forecast
  POST /api/compare              → two-city comparison
  POST /api/household            → household energy calculator
  POST /api/industrial           → industrial energy calculator
  GET  /api/dataset/info         → dataset & model metrics
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os, sys, math, traceback

sys.path.insert(0, os.path.dirname(__file__))

from utils.weather_api import WeatherAPI
from models.solar_model import SolarPowerPredictor
from models.wind_model  import WindPowerPredictor

app = Flask(
    __name__,
    static_folder=os.path.join(os.path.dirname(__file__), "..", "Frontend"),
    static_url_path="",
)
CORS(app, resources={r"/*": {"origins": "*"}})

weather_api      = WeatherAPI()
solar_predictor  = SolarPowerPredictor()
wind_predictor   = WindPowerPredictor()

# ── Household appliance power data (W) ────────────────────────────────────
HOUSEHOLD_APPLIANCES = {
    "lights"        : {"label": "LED Lights (10 bulbs)",   "watts": 100 },
    "fan"           : {"label": "Ceiling Fan",              "watts": 75  },
    "fridge"        : {"label": "Refrigerator",             "watts": 150 },
    "tv"            : {"label": "LED TV (43\")",            "watts": 80  },
    "ac"            : {"label": "Air Conditioner (1.5T)",   "watts": 1500},
    "washing_machine": {"label": "Washing Machine",         "watts": 500 },
    "microwave"     : {"label": "Microwave Oven",           "watts": 900 },
    "geyser"        : {"label": "Water Heater / Geyser",   "watts": 2000},
    "computer"      : {"label": "Desktop Computer",         "watts": 200 },
    "pump"          : {"label": "Water Pump",               "watts": 750 },
}

# ── Industrial sector reference loads (kW per unit) ───────────────────────
INDUSTRIAL_PROFILES = {
    "small_factory"    : {"label": "Small Factory",           "load_kw": 50  },
    "medium_factory"   : {"label": "Medium Factory",          "load_kw": 200 },
    "large_factory"    : {"label": "Large Factory",           "load_kw": 1000},
    "hospital"         : {"label": "Hospital (100-bed)",      "load_kw": 300 },
    "school"           : {"label": "School / College",        "load_kw": 50  },
    "shopping_mall"    : {"label": "Shopping Mall",           "load_kw": 500 },
    "data_center"      : {"label": "Data Centre (small)",     "load_kw": 800 },
    "water_treatment"  : {"label": "Water Treatment Plant",   "load_kw": 150 },
    "cold_storage"     : {"label": "Cold Storage Facility",   "load_kw": 120 },
    "textile_mill"     : {"label": "Textile Mill",            "load_kw": 400 },
}

# ─────────────────────────────────────────────────────────────────────────
# helpers
# ─────────────────────────────────────────────────────────────────────────
def _fetch_and_predict(city=None, lat=None, lon=None):
    current, forecast_data = weather_api.get_weather(city=city, lat=lat, lon=lon)
    forecasts = forecast_data["forecasts"]

    solar_cur  = solar_predictor.predict(current)
    wind_cur   = wind_predictor.predict(current)
    solar_fore = solar_predictor.predict_forecast(forecasts)
    wind_fore  = wind_predictor.predict_forecast(forecasts)
    timestamps = [f["timestamp"] for f in solar_fore]

    total_kw   = solar_cur["predicted_power_kw"] + wind_cur["predicted_power_kw"]
    return {
        "location": {
            "name": current["location"],
            "lat" : current["lat"],
            "lon" : current["lon"],
        },
        "current_weather": current,
        "current_predictions": {
            "solar"        : solar_cur,
            "wind"         : wind_cur,
            "total_power_kw": round(total_kw, 3),
        },
        "forecast": {
            "timestamps": timestamps,
            "solar"     : solar_fore,
            "wind"      : wind_fore,
        },
    }

# ─────────────────────────────────────────────────────────────────────────
# Static routes
# ─────────────────────────────────────────────────────────────────────────
@app.route("/")
def serve_index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/<path:path>")
def serve_static(path):
    return send_from_directory(app.static_folder, path)

# ─────────────────────────────────────────────────────────────────────────
# POST /api/predict  — single city
# ─────────────────────────────────────────────────────────────────────────
@app.route("/api/predict", methods=["POST"])
def predict():
    try:
        d    = request.get_json()
        city = d.get("city")
        lat  = d.get("lat")
        lon  = d.get("lon")
        return jsonify(_fetch_and_predict(city=city, lat=lat, lon=lon))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ─────────────────────────────────────────────────────────────────────────
# POST /api/compare  — two cities side by side
# ─────────────────────────────────────────────────────────────────────────
@app.route("/api/compare", methods=["POST"])
def compare():
    try:
        d      = request.get_json()
        city1  = d.get("city1")
        city2  = d.get("city2")
        if not city1 or not city2:
            return jsonify({"error": "Both city1 and city2 are required"}), 400

        result1 = _fetch_and_predict(city=city1)
        result2 = _fetch_and_predict(city=city2)

        # Determine winner per metric
        s1  = result1["current_predictions"]["solar"]["predicted_power_kw"]
        w1  = result1["current_predictions"]["wind"]["predicted_power_kw"]
        t1  = result1["current_predictions"]["total_power_kw"]
        s2  = result2["current_predictions"]["solar"]["predicted_power_kw"]
        w2  = result2["current_predictions"]["wind"]["predicted_power_kw"]
        t2  = result2["current_predictions"]["total_power_kw"]

        comparison = {
            "solar_winner"  : result1["location"]["name"] if s1 >= s2 else result2["location"]["name"],
            "wind_winner"   : result1["location"]["name"] if w1 >= w2 else result2["location"]["name"],
            "total_winner"  : result1["location"]["name"] if t1 >= t2 else result2["location"]["name"],
            "solar_diff_kw" : round(abs(s1 - s2), 3),
            "wind_diff_kw"  : round(abs(w1 - w2), 3),
            "total_diff_kw" : round(abs(t1 - t2), 3),
        }

        return jsonify({
            "city1"     : result1,
            "city2"     : result2,
            "comparison": comparison,
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ─────────────────────────────────────────────────────────────────────────
# POST /api/household  — household energy coverage
# ─────────────────────────────────────────────────────────────────────────
@app.route("/api/household", methods=["POST"])
def household():
    try:
        d         = request.get_json()
        city      = d.get("city")
        lat       = d.get("lat")
        lon       = d.get("lon")
        appliances = d.get("appliances", {})   # {"lights": 3, "fan": 2, ...}
        num_houses = int(d.get("num_houses", 1))

        forecast  = _fetch_and_predict(city=city, lat=lat, lon=lon)
        total_kw  = forecast["current_predictions"]["total_power_kw"]

        # Calculate total load requested
        load_w = 0
        breakdown = []
        for key, qty in appliances.items():
            if key in HOUSEHOLD_APPLIANCES and qty > 0:
                w   = HOUSEHOLD_APPLIANCES[key]["watts"] * qty
                load_w += w
                breakdown.append({
                    "appliance": HOUSEHOLD_APPLIANCES[key]["label"],
                    "quantity" : qty,
                    "power_w"  : HOUSEHOLD_APPLIANCES[key]["watts"],
                    "total_w"  : w,
                })

        load_kw         = load_w / 1000
        per_house_kw    = load_kw * num_houses
        houses_supported= (total_kw / load_kw) if load_kw > 0 else 0
        coverage_pct    = min(total_kw / per_house_kw * 100, 100) if per_house_kw > 0 else 0
        surplus_kw      = max(total_kw - per_house_kw, 0)
        deficit_kw      = max(per_house_kw - total_kw, 0)

        return jsonify({
            "forecast"         : forecast,
            "appliance_catalog": HOUSEHOLD_APPLIANCES,
            "input_appliances" : breakdown,
            "load_per_house_kw": round(load_kw, 3),
            "num_houses"       : num_houses,
            "total_load_kw"    : round(per_house_kw, 3),
            "total_generated_kw": round(total_kw, 3),
            "houses_supported" : round(houses_supported, 1),
            "coverage_pct"     : round(coverage_pct, 1),
            "surplus_kw"       : round(surplus_kw, 3),
            "deficit_kw"       : round(deficit_kw, 3),
            "status"           : "sufficient" if total_kw >= per_house_kw else "insufficient",
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ─────────────────────────────────────────────────────────────────────────
# POST /api/industrial  — industrial energy coverage
# ─────────────────────────────────────────────────────────────────────────
@app.route("/api/industrial", methods=["POST"])
def industrial():
    try:
        d            = request.get_json()
        city         = d.get("city")
        lat          = d.get("lat")
        lon          = d.get("lon")
        sector       = d.get("sector", "small_factory")
        num_units    = int(d.get("num_units", 1))
        shift_hours  = int(d.get("shift_hours", 8))   # hours/day plant operates

        if sector not in INDUSTRIAL_PROFILES:
            return jsonify({"error": f"Unknown sector: {sector}"}), 400

        forecast     = _fetch_and_predict(city=city, lat=lat, lon=lon)
        total_kw     = forecast["current_predictions"]["total_power_kw"]

        profile      = INDUSTRIAL_PROFILES[sector]
        unit_load_kw = profile["load_kw"]
        total_load   = unit_load_kw * num_units
        daily_kwh    = total_load * shift_hours

        # How many units can be powered?
        units_powered  = total_kw / unit_load_kw if unit_load_kw > 0 else 0
        coverage_pct   = min(total_kw / total_load * 100, 100) if total_load > 0 else 0
        surplus_kw     = max(total_kw - total_load, 0)
        deficit_kw     = max(total_load - total_kw, 0)
        co2_saved_kg   = round(total_kw * 0.82, 2)   # 0.82 kg CO2/kWh (India grid)
        daily_saving_inr = round(total_kw * shift_hours * 8.5, 2)  # ₹8.5/kWh avg

        return jsonify({
            "forecast"         : forecast,
            "industrial_catalog": INDUSTRIAL_PROFILES,
            "sector"           : sector,
            "sector_label"     : profile["label"],
            "unit_load_kw"     : unit_load_kw,
            "num_units"        : num_units,
            "total_load_kw"    : round(total_load, 3),
            "total_generated_kw": round(total_kw, 3),
            "units_powered"    : round(units_powered, 2),
            "coverage_pct"     : round(coverage_pct, 1),
            "surplus_kw"       : round(surplus_kw, 3),
            "deficit_kw"       : round(deficit_kw, 3),
            "daily_energy_kwh" : round(daily_kwh, 2),
            "co2_saved_kg_hr"  : co2_saved_kg,
            "daily_saving_inr" : daily_saving_inr,
            "shift_hours"      : shift_hours,
            "status"           : "sufficient" if total_kw >= total_load else "insufficient",
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ─────────────────────────────────────────────────────────────────────────
# GET /api/dataset/info  — show dataset & model metrics to guide
# ─────────────────────────────────────────────────────────────────────────
@app.route("/api/dataset/info", methods=["GET"])
def dataset_info():
    import os
    data_dir   = os.path.join(os.path.dirname(__file__), "data")
    counts     = {}
    for fname in ["solar_train", "solar_test", "solar_full", "wind_train", "wind_test", "wind_full"]:
        fpath = os.path.join(data_dir, f"{fname}.csv")
        if os.path.exists(fpath):
            import pandas as pd
            counts[fname] = len(pd.read_csv(fpath))
        else:
            counts[fname] = 0

    return jsonify({
        "dataset_sources": [
            {
                "name"   : "Solar Power Generation Data",
                "source" : "Kaggle",
                "url"    : "https://www.kaggle.com/datasets/anikannal/solar-power-generation-data",
                "license": "CC0 Public Domain",
                "schema" : ["DATE_TIME","PLANT_ID","DC_POWER","AC_POWER",
                            "IRRADIATION","AMBIENT_TEMPERATURE","MODULE_TEMPERATURE"],
            },
            {
                "name"   : "Wind Power Forecasting",
                "source" : "Kaggle",
                "url"    : "https://www.kaggle.com/datasets/theforcecoder/wind-power-forecasting",
                "license": "CC0 Public Domain",
                "schema" : ["Datetime","Wind Speed (m/s)","Wind Direction (°)",
                            "Temperature (°C)","Humidity (%)","Pressure (hPa)","Active Power (kW)"],
            },
        ],
        "split": {"train": "70%", "test": "30%", "random_state": 42},
        "algorithm": "Random Forest Regressor (sklearn)",
        "hyperparameters": {
            "n_estimators": 200, "max_depth": 25,
            "max_features": "sqrt", "min_samples_leaf": 2,
        },
        "solar_features": [
            "IRRADIATION","AMBIENT_TEMPERATURE","MODULE_TEMPERATURE",
            "cloud_cover","humidity","hour","month",
            "is_daytime","clear_sky_index","temp_factor",
            "hour_sin","hour_cos","month_sin","month_cos",
        ],
        "wind_features": [
            "Wind Speed (m/s)","wind_speed_squared","wind_speed_cubed",
            "Temperature (°C)","Humidity (%)","Pressure (hPa)",
            "air_density","wind_power_density",
            "hour","month","hour_sin","hour_cos",
            "month_sin","month_cos","wind_dir_sin","wind_dir_cos",
        ],
        "record_counts": counts,
        "physical_constants": {
            "solar_panel_area_m2"  : 1.6,
            "solar_efficiency"     : "20%",
            "num_solar_panels"     : 100,
            "turbine_blade_radius_m": 40,
            "turbine_cp"           : 0.35,
            "num_turbines"         : 10,
            "cut_in_speed_ms"      : 3.0,
            "rated_speed_ms"       : 12.0,
            "cut_out_speed_ms"     : 25.0,
        },
    })


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  RenewCast AI — Advanced Energy Forecasting System")
    print("=" * 60)
    print("  URL  : http://127.0.0.1:5000")
    print("  Split: 70% train / 30% test")
    print("  Algo : Random Forest (Solar + Wind)")
    print("=" * 60 + "\n")
    app.run(debug=True, port=5000, host="127.0.0.1")
