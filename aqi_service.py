"""aqi_service.py — WAQI live AQI fetching service for AirSense."""
import os
import requests
from dotenv import load_dotenv

load_dotenv()
AQICN_API_KEY = os.getenv("AQICN_API_KEY")
WAQI_BASE = "https://api.waqi.info/feed"


def classify_aqi(aqi: int) -> str:
    """Classify AQI integer into standard level string."""
    if aqi <= 50:  return "good"
    if aqi <= 100: return "moderate"
    if aqi <= 150: return "unhealthy_sensitive"
    if aqi <= 200: return "unhealthy"
    if aqi <= 300: return "very_unhealthy"
    return "hazardous"


def _parse_waqi_response(data: dict, fallback_city: str) -> dict:
    """
    Parse WAQI API response dict into clean AirSense format.
    Uses .get() with fallbacks for every field — WAQI schema varies by station.
    """
    d = data["data"]
    geo = d.get("city", {}).get("geo", [None, None])
    aqi = int(d["aqi"])
    return {
        "aqi":        aqi,
        "level":      classify_aqi(aqi),
        "city":       d.get("city", {}).get("name", fallback_city),
        "station":    d.get("city", {}).get("name", ""),
        "dominant":   d.get("dominentpol", "pm25"),
        "pm25":       d.get("iaqi", {}).get("pm25", {}).get("v"),
        "pm10":       d.get("iaqi", {}).get("pm10", {}).get("v"),
        "no2":        d.get("iaqi", {}).get("no2",  {}).get("v"),
        "o3":         d.get("iaqi", {}).get("o3",   {}).get("v"),
        "updated_at": d.get("time", {}).get("s", ""),
        "lat":        geo[0] if geo else None,
        "lon":        geo[1] if geo else None,
    }


def get_city_aqi(city: str) -> dict | None:
    """
    Fetch live AQI for a city name from WAQI API.
    Returns parsed dict or None on any failure.
    """
    url = f"{WAQI_BASE}/{city}/?token={AQICN_API_KEY}"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get("status") != "ok":
            print(f"[AQIService] Non-ok status for city: {city}")
            return None
        return _parse_waqi_response(data, city)
    except Exception as e:
        print(f"[AQIService] Error fetching {city}: {e}")
        return None


def get_nearest_aqi(lat: float, lon: float) -> dict | None:
    """
    Fetch AQI for nearest WAQI station to coordinates.
    Returns parsed dict or None on any failure.
    """
    url = f"{WAQI_BASE}/geo:{lat};{lon}/?token={AQICN_API_KEY}"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get("status") != "ok":
            print(f"[AQIService] Non-ok status for geo: {lat},{lon}")
            return None
        return _parse_waqi_response(data, f"{lat},{lon}")
    except Exception as e:
        print(f"[AQIService] Error fetching geo {lat},{lon}: {e}")
        return None
