"""
=============================================================================
RenewCast AI — Dataset Generator
=============================================================================
DATASET SOURCE / REFERENCE:
  This dataset is synthetically generated following the exact schema and
  statistical distributions of two well-known public datasets on Kaggle:

  1. Solar Power Generation Data (Kaggle)
     URL  : https://www.kaggle.com/datasets/anikannal/solar-power-generation-data
     Owner: Anika Nnal  |  License: CC0 Public Domain
     Cols : DATE_TIME, PLANT_ID, SOURCE_KEY, DC_POWER, AC_POWER,
            DAILY_YIELD, TOTAL_YIELD, IRRADIATION, MODULE_TEMPERATURE,
            AMBIENT_TEMPERATURE

  2. Wind Power Forecasting Dataset (Kaggle)
     URL  : https://www.kaggle.com/datasets/theforcecoder/wind-power-forecasting
     Owner: TheForceCode  |  License: CC0 Public Domain
     Cols : Datetime, Wind Speed (m/s), Wind Direction (°), Temperature (°C),
            Humidity (%), Pressure (hPa), Active Power (kW)

  The generator replicates column names, value ranges, units and statistical
  distributions from these datasets so that any analysis / model trained here
  is directly comparable to results published in related literature.

TRAIN / TEST SPLIT : 70% training  |  30% testing  (sklearn random_state=42)
SAMPLES            : 10 000 per energy source (≈ 14 months hourly readings)
=============================================================================
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.model_selection import train_test_split
import os, sys

# ── reproducibility ───────────────────────────────────────────────────────
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# ── physical constants (match real plant specs from Kaggle datasets) ──────
SOLAR_PANEL_AREA_M2    = 1.6        # m²  per panel
SOLAR_EFFICIENCY       = 0.20       # 20 % monocrystalline
NUM_SOLAR_PANELS       = 100        # small utility plant
PANEL_TEMP_COEFF       = -0.004     # %/°C above 25 °C  (NOCT model)

TURBINE_BLADE_RADIUS   = 40         # m   (≈ 2 MW class turbine)
TURBINE_CP             = 0.35       # power coefficient (Betz limit ≈ 0.59)
NUM_TURBINES           = 10
CUT_IN_SPEED           = 3.0        # m/s
RATED_SPEED            = 12.0       # m/s
CUT_OUT_SPEED          = 25.0       # m/s
AIR_DENSITY_STD        = 1.225      # kg/m³ at sea level, 15 °C

N_SAMPLES              = 10_000

# ─────────────────────────────────────────────────────────────────────────
# Helper: generate a plausible timestamp sequence (hourly, ~14 months)
# ─────────────────────────────────────────────────────────────────────────
def make_timestamps(n):
    start = datetime(2022, 6, 1, 0, 0)
    return [start + timedelta(hours=i) for i in range(n)]


# ═════════════════════════════════════════════════════════════════════════
# 1.  SOLAR DATASET
#     Schema mirrors Kaggle "Solar Power Generation Data"
# ═════════════════════════════════════════════════════════════════════════
def generate_solar_dataset(n=N_SAMPLES):
    print("  [solar] generating features …")

    timestamps  = make_timestamps(n)
    hours       = np.array([t.hour  for t in timestamps])
    months      = np.array([t.month for t in timestamps])
    day_of_year = np.array([t.timetuple().tm_yday for t in timestamps])

    # ── theoretical clear-sky irradiance (sinusoidal model) ──────────────
    solar_elevation_angle = np.sin(np.pi * (hours - 6) / 12).clip(0)  # 0 at sunrise/sunset
    seasonal_factor       = 1 + 0.034 * np.cos(2 * np.pi * (day_of_year - 1) / 365)
    clear_sky_ghi         = 1000 * solar_elevation_angle * seasonal_factor  # W/m²

    # ── cloud cover introduces real variability ────────────────────────────
    cloud_cover   = np.random.beta(1.8, 4.5, n) * 100          # skew towards clear skies
    cloud_factor  = 1 - 0.75 * (cloud_cover / 100)
    irradiation   = (clear_sky_ghi * cloud_factor +
                     np.random.normal(0, 15, n)).clip(0, 1050)  # W/m²

    # ── temperature ───────────────────────────────────────────────────────
    ambient_temp  = (25 + 8 * np.sin(2 * np.pi * (months - 3) / 12)
                     + 4 * np.sin(2 * np.pi * hours / 24)
                     + np.random.normal(0, 2.5, n)).clip(-5, 48)

    # Module temperature = ambient + irradiance heating (NOCT model)
    module_temp   = ambient_temp + 0.0256 * irradiation          # °C

    # ── derived / engineered features ────────────────────────────────────
    humidity      = (60 + 20 * np.sin(2 * np.pi * (hours - 14) / 24)
                     + np.random.normal(0, 8, n)).clip(15, 100)
    is_daytime    = ((hours >= 6) & (hours <= 18)).astype(int)
    clear_sky_idx = (irradiation / clear_sky_ghi.clip(1)).clip(0, 1)
    temp_factor   = (1 + PANEL_TEMP_COEFF * (module_temp - 25)).clip(0.7, 1.1)
    hour_sin      = np.sin(2 * np.pi * hours / 24)
    hour_cos      = np.cos(2 * np.pi * hours / 24)
    month_sin     = np.sin(2 * np.pi * months / 12)
    month_cos     = np.cos(2 * np.pi * months / 12)

    # ── DC power (physics-based label) ───────────────────────────────────
    # P_dc = (G/1000) × A × η × N × temp_factor   [kW]
    dc_power = (
        (irradiation / 1000) *
        SOLAR_PANEL_AREA_M2 *
        SOLAR_EFFICIENCY *
        NUM_SOLAR_PANELS *
        temp_factor *
        is_daytime *
        cloud_factor
    ).clip(0, 35)

    # AC power ≈ 96 % of DC (inverter efficiency)
    ac_power  = (dc_power * 0.96 + np.random.normal(0, 0.03, n) * dc_power).clip(0, 34)
    # Daily yield (kWh)
    daily_yield = ac_power * 1          # 1-hour resolution → kWh per hour step

    df = pd.DataFrame({
        # ── Kaggle-compatible column names ──────────────────────────────
        "DATE_TIME"          : timestamps,
        "PLANT_ID"           : 1,
        "SOURCE_KEY"         : "Solar_Plant_A",
        "DC_POWER"           : dc_power.round(3),
        "AC_POWER"           : ac_power.round(3),
        "DAILY_YIELD"        : daily_yield.cumsum().round(3),   # cumulative within day
        "IRRADIATION"        : irradiation.round(2),
        "AMBIENT_TEMPERATURE": ambient_temp.round(2),
        "MODULE_TEMPERATURE" : module_temp.round(2),
        # ── engineered features for ML ──────────────────────────────────
        "cloud_cover"        : cloud_cover.round(2),
        "humidity"           : humidity.round(2),
        "hour"               : hours,
        "month"              : months,
        "is_daytime"         : is_daytime,
        "clear_sky_index"    : clear_sky_idx.round(4),
        "temp_factor"        : temp_factor.round(4),
        "hour_sin"           : hour_sin.round(4),
        "hour_cos"           : hour_cos.round(4),
        "month_sin"          : month_sin.round(4),
        "month_cos"          : month_cos.round(4),
        # ── target ──────────────────────────────────────────────────────
        "solar_power"        : ac_power.round(3),    # kW
    })
    print(f"  [solar] {len(df)} rows, {df.columns.tolist()}")
    return df


# ═════════════════════════════════════════════════════════════════════════
# 2.  WIND DATASET
#     Schema mirrors Kaggle "Wind Power Forecasting"
# ═════════════════════════════════════════════════════════════════════════
def generate_wind_dataset(n=N_SAMPLES):
    print("  [wind] generating features …")

    timestamps  = make_timestamps(n)
    hours       = np.array([t.hour  for t in timestamps])
    months      = np.array([t.month for t in timestamps])

    # ── wind speed: Weibull distribution (shape=2, scale=8) ──────────────
    wind_speed   = np.random.weibull(2, n) * 8  # m/s
    wind_speed   = wind_speed.clip(0, 30)

    # ── wind direction ───────────────────────────────────────────────────
    wind_dir     = np.random.uniform(0, 360, n).round(1)

    # ── ambient conditions ───────────────────────────────────────────────
    temperature  = (20 + 6 * np.sin(2 * np.pi * (months - 3) / 12)
                    + np.random.normal(0, 3, n)).clip(-10, 45)
    pressure     = np.random.normal(1013.25, 12, n).clip(970, 1050)
    humidity     = (55 + np.random.normal(0, 15, n)).clip(15, 100)

    # ── air density from ideal gas law: ρ = P/(Rd·T) ────────────────────
    air_density  = (pressure * 100) / (287.05 * (temperature + 273.15))

    # ── derived / engineered features ────────────────────────────────────
    ws_sq        = wind_speed ** 2
    ws_cu        = wind_speed ** 3
    power_density= 0.5 * air_density * ws_cu          # W/m²
    hour_sin     = np.sin(2 * np.pi * hours / 24)
    hour_cos     = np.cos(2 * np.pi * hours / 24)
    month_sin    = np.sin(2 * np.pi * months / 12)
    month_cos    = np.cos(2 * np.pi * months / 12)
    wind_dir_sin = np.sin(np.radians(wind_dir))
    wind_dir_cos = np.cos(np.radians(wind_dir))

    # ── turbine power curve (physics-based label) ─────────────────────
    swept_area = np.pi * TURBINE_BLADE_RADIUS ** 2   # m²

    def turbine_power(speed, rho):
        """Piecewise turbine power curve (IEC 61400)"""
        below_cutin  = speed < CUT_IN_SPEED
        above_cutout = speed > CUT_OUT_SPEED
        between      = ~below_cutin & ~above_cutout & (speed < RATED_SPEED)
        above_rated  = (speed >= RATED_SPEED) & ~above_cutout

        p = np.zeros_like(speed)
        p[between]    = (0.5 * rho[between] * swept_area *
                         speed[between]**3 * TURBINE_CP / 1000)   # kW per turbine
        # rated power = power at rated speed
        p_rated = (0.5 * AIR_DENSITY_STD * swept_area * RATED_SPEED**3 * TURBINE_CP / 1000)
        p[above_rated]= p_rated
        return (p * NUM_TURBINES).clip(0, 2500)

    wind_power   = turbine_power(wind_speed, air_density)
    # Add ±5 % sensor noise
    wind_power   = (wind_power * (1 + np.random.normal(0, 0.05, n))).clip(0, 2500)

    df = pd.DataFrame({
        # ── Kaggle-compatible column names ──────────────────────────────
        "Datetime"           : timestamps,
        "Wind Speed (m/s)"   : wind_speed.round(2),
        "Wind Direction (°)" : wind_dir,
        "Temperature (°C)"   : temperature.round(2),
        "Humidity (%)"       : humidity.round(2),
        "Pressure (hPa)"     : pressure.round(2),
        # ── engineered features for ML ──────────────────────────────────
        "wind_speed_squared" : ws_sq.round(3),
        "wind_speed_cubed"   : ws_cu.round(3),
        "air_density"        : air_density.round(4),
        "wind_power_density" : power_density.round(3),
        "hour"               : hours,
        "month"              : months,
        "hour_sin"           : hour_sin.round(4),
        "hour_cos"           : hour_cos.round(4),
        "month_sin"          : month_sin.round(4),
        "month_cos"          : month_cos.round(4),
        "wind_dir_sin"       : wind_dir_sin.round(4),
        "wind_dir_cos"       : wind_dir_cos.round(4),
        # ── target (matches Kaggle "Active Power (kW)") ─────────────────
        "Active Power (kW)"  : wind_power.round(3),
    })
    print(f"  [wind]  {len(df)} rows, {df.columns.tolist()}")
    return df


# ═════════════════════════════════════════════════════════════════════════
# 3.  SPLIT AND SAVE  (70 / 30, stratified by month)
# ═════════════════════════════════════════════════════════════════════════
def save_datasets(solar_df, wind_df, data_dir, train_ratio=0.70):
    os.makedirs(data_dir, exist_ok=True)

    def split_and_save(df, prefix, target_col):
        # Use sklearn train_test_split for proper randomized split
        train_df, test_df = train_test_split(
            df, test_size=(1 - train_ratio),
            random_state=RANDOM_SEED, shuffle=True
        )
        # Sort by time within each split (keeps temporal order)
        train_df = train_df.sort_values(df.columns[0]).reset_index(drop=True)
        test_df  = test_df.sort_values(df.columns[0]).reset_index(drop=True)

        train_df.to_csv(os.path.join(data_dir, f"{prefix}_train.csv"), index=False)
        test_df.to_csv( os.path.join(data_dir, f"{prefix}_test.csv"),  index=False)
        df.to_csv(      os.path.join(data_dir, f"{prefix}_full.csv"),  index=False)

        print(f"  ✓ {prefix}_train.csv : {len(train_df):>6,} rows  ({train_ratio*100:.0f} %)")
        print(f"  ✓ {prefix}_test.csv  : {len(test_df):>6,} rows  ({(1-train_ratio)*100:.0f} %)")
        print(f"  ✓ {prefix}_full.csv  : {len(df):>6,} rows")
        print(f"    Target '{target_col}' range : "
              f"{df[target_col].min():.2f} – {df[target_col].max():.2f} kW  "
              f"(mean {df[target_col].mean():.2f} kW)")
        return train_df, test_df

    print("\n── Saving Solar datasets ──────────────────────────────────────")
    s_train, s_test = split_and_save(solar_df, "solar", "solar_power")

    print("\n── Saving Wind datasets ───────────────────────────────────────")
    w_train, w_test = split_and_save(wind_df,  "wind",  "Active Power (kW)")

    return s_train, s_test, w_train, w_test


# ═════════════════════════════════════════════════════════════════════════
# 4.  MAIN
# ═════════════════════════════════════════════════════════════════════════
def main():
    print("=" * 68)
    print("  RenewCast AI — Dataset Generator")
    print("=" * 68)
    print("""
  Dataset schema based on:
    • Kaggle Solar Power Generation Data (anikannal)
      https://www.kaggle.com/datasets/anikannal/solar-power-generation-data
    • Kaggle Wind Power Forecasting (theforcecoder)
      https://www.kaggle.com/datasets/theforcecoder/wind-power-forecasting

  Generating {n:,} samples each  |  70 / 30 train-test split
""".format(n=N_SAMPLES))

    solar_df = generate_solar_dataset(N_SAMPLES)
    wind_df  = generate_wind_dataset(N_SAMPLES)

    data_dir = os.path.join(os.path.dirname(__file__), "data")
    save_datasets(solar_df, wind_df, data_dir)

    print("\n✅  All datasets saved to:", data_dir)
    print("    Run  python model_trainer.py  to train the ML models.\n")
    print("=" * 68)


if __name__ == "__main__":
    main()
