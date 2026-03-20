"""forecast_service.py — OpenMeteo 24-hour weather + AQ forecast for AirSense."""
import openmeteo_requests
import requests_cache
import pandas as pd
from retry_requests import retry

# Module-level client (shared, cached, with auto-retry)
_cache = requests_cache.CachedSession('.cache', expire_after=3600)
_retry = retry(_cache, retries=5, backoff_factor=0.2)
om = openmeteo_requests.Client(session=_retry)

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def get_24h_forecast(lat: float, lon: float) -> dict:
    """
    Fetch 24-hour hourly weather + air quality forecast via OpenMeteo.
    No API key required. Responses cached for 1 hour.
    Returns safe default dict on any failure — never raises.
    """
    _safe_default = {
        "best_outdoor_window": None,
        "best_window_pm25":    None,
        "hourly_summary":      [],
    }

    try:
        weather_resp = om.weather_api(WEATHER_URL, params={
            "latitude": lat, "longitude": lon,
            "hourly": ["temperature_2m", "wind_speed_10m",
                       "precipitation", "relative_humidity_2m"],
            "timezone": "Asia/Kolkata",
            "forecast_days": 2,
        })[0]

        aq_resp = om.weather_api(AQ_URL, params={
            "latitude": lat, "longitude": lon,
            "hourly": ["pm2_5", "pm10", "ozone", "nitrogen_dioxide"],
            "timezone": "Asia/Kolkata",
            "forecast_days": 2,
        })[0]

        w = weather_resp.Hourly()
        a = aq_resp.Hourly()

        times = pd.date_range(
            start=pd.to_datetime(w.Time(), unit="s", utc=True)
                    .tz_convert("Asia/Kolkata"),
            periods=w.Variables(0).ValuesAsNumpy().size,
            freq="h",
        )

        df = pd.DataFrame({
            "time":     times,
            "temp_c":   w.Variables(0).ValuesAsNumpy(),
            "wind_kmh": w.Variables(1).ValuesAsNumpy(),
            "rain_mm":  w.Variables(2).ValuesAsNumpy(),
            "humidity": w.Variables(3).ValuesAsNumpy(),
            "pm25":     a.Variables(0).ValuesAsNumpy(),
            "pm10":     a.Variables(1).ValuesAsNumpy(),
            "ozone":    a.Variables(2).ValuesAsNumpy(),
            "no2":      a.Variables(3).ValuesAsNumpy(),
        }).head(24)

        # Best outdoor window: lowest PM2.5 during daylight hours (6am-8pm)
        daylight = df[(df["time"].dt.hour >= 6) & (df["time"].dt.hour <= 20)]
        if not daylight.empty:
            best_row = daylight.loc[daylight["pm25"].idxmin()]
            best_window = best_row["time"].strftime("%I:%M %p")
            best_pm25 = round(float(best_row["pm25"]), 1)
        else:
            # Fallback to absolute minimum if daylight is somehow empty
            best_row = df.loc[df["pm25"].idxmin()]
            best_window = best_row["time"].strftime("%I:%M %p")
            best_pm25 = round(float(best_row["pm25"]), 1)

        # Hourly summary every 2 hours
        summary = []
        for i, (_, row) in enumerate(df.iterrows()):
            if i % 2 == 0:
                summary.append({
                    "hour":    row["time"].strftime("%I %p"),
                    "pm25":    round(float(row["pm25"]), 1),
                    "wind":    round(float(row["wind_kmh"]), 1),
                    "rain_mm": round(float(row["rain_mm"]), 2),
                    "temp_c":  round(float(row["temp_c"]), 1),
                })

        return {
            "best_outdoor_window": best_window,
            "best_window_pm25":    best_pm25,
            "hourly_summary":      summary,
        }

    except Exception as e:
        print(f"[ForecastService] Error at lat={lat}, lon={lon}: {e}")
        import traceback
        traceback.print_exc()
        return _safe_default
