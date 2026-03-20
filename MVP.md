# MVP.md — AirSense: Hyper-Local AQI Intelligence Platform

> **Challenge Alignment:**
> Unstructured inputs → city names, user types, activity schedules, commute routes
> Complex systems → WAQI live sensors + OpenMeteo 24hr forecast + Gemini reasoning
> Life-saving outputs → personalised health advice, school activity alerts, safe commute plans
>
> **Stack:** Python 3.11 + FastAPI + Gemini 2.0 Flash + WAQI (aqicn.org) + OpenMeteo

---

## 🌬️ Project: AirSense — Your Air. Your Plan. Your Safety.

### One-Line Pitch
> "Tell us who you are and where you're going — AirSense tells you when it's safe,
> which route is cleanest, and what your school must know right now."

### The 3 Features

```
┌────────────────────────────────────────────────────────────┐
│  Tab 1 — Citizen AQI Dashboard                             │
│  User inputs: city + persona (child / elderly / etc.)      │
│  Output: Live AQI gauge + 24hr trend + Gemini health advice│
│          + Best outdoor window + Mask recommendation        │
├────────────────────────────────────────────────────────────┤
│  Tab 2 — School Safety Tool                                │
│  Teacher inputs: school + activity + planned time           │
│  Output: Safe / Postpone / Cancel verdict + reason          │
│          + Recommended safer time + Copyable parent alert   │
├────────────────────────────────────────────────────────────┤
│  Tab 3 — Clean Commute Planner                             │
│  User inputs: origin + destination + mode + time            │
│  Output: Route pollution risk + Best departure time         │
│          + Protection tips + Google Maps embed              │
└────────────────────────────────────────────────────────────┘
```

### Wow Moment for Judges
Teacher types → "Sports Day, DPS Hyderabad, 10:30 AM, Primary"
AirSense fetches live AQI (178 — Unhealthy), checks 24hr forecast
(PM2.5 drops to 58 at 2:30 PM due to afternoon winds), returns in 8 seconds:

**"⚠️ POSTPONE — Move Sports Day to 2:30 PM"**
+ Ready-to-send parent message: *"Dear Parents, due to poor air quality (AQI 178)
outdoor sports has been rescheduled to 2:30 PM. — DPS Hyderabad"*

---

## 🏗️ Tech Stack

```
Backend         Python 3.11+, FastAPI, Uvicorn
AI              google-generativeai SDK → Gemini 2.0 Flash
                Google Search Grounding enabled
Live AQI        WAQI / AQICN API → https://api.waqi.info/feed/{city}/?token={AQICN_API_KEY}
24hr Forecast   openmeteo-requests → PM2.5, PM10, ozone, wind, rain, temperature
UI              Jinja2 + Vanilla JS + CSS (no framework)
Google Services Gemini + Search Grounding + Maps embed + Google Fonts
```

---

## 📦 requirements.txt

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
google-generativeai==0.8.3
python-dotenv==1.0.1
httpx==0.27.2
requests==2.32.3
openmeteo-requests==0.3.0
requests-cache==1.2.1
retry-requests==2.0.0
pandas==2.2.2
jinja2==3.1.4
python-multipart==0.0.12
```

> Note: `requests` is used for WAQI (sync, matches your existing code pattern).
> `httpx` is used for any async HTTP calls in FastAPI routes.

---

## 📁 File Structure

```
/airsense/
  ├── main.py                ← FastAPI app + all 3 routes
  ├── aqi_service.py         ← WAQI live AQI (your existing pattern)
  ├── forecast_service.py    ← OpenMeteo 24hr forecast
  ├── gemini_service.py      ← 3 Gemini functions (one per feature)
  ├── prompt_builder.py      ← 3 prompt builders
  ├── models.py              ← Pydantic request models
  ├── requirements.txt
  ├── .env                   ← Keys only, never commit
  ├── /templates/
  │   └── index.html
  ├── /static/
  │   ├── style.css
  │   └── app.js
  └── README.md
```

---

## 🔑 .env File

```env
GEMINI_API_KEY=your_new_gemini_key_here
AQICN_API_KEY=your_new_waqi_token_here
GEMINI_MODEL=gemini-2.0-flash-exp
APP_PORT=8000
```

> ⚠️ Regenerate both keys before the hackathon.
> Gemini: https://aistudio.google.com/app/apikey
> WAQI:   https://aqicn.org/data-platform/token/

---

## 📋 Step-by-Step Build Plan

---

### PHASE 0 — Setup (5 min)

```bash
mkdir airsense && cd airsense
pip install -r requirements.txt
```

Quick verify (delete after):
```python
# test_keys.py
import os, requests
from dotenv import load_dotenv
load_dotenv()

token = os.getenv("AQICN_API_KEY")
r = requests.get(f"https://api.waqi.info/feed/hyderabad/?token={token}", timeout=10)
print("WAQI status:", r.json().get("status"))   # should print: ok
print("AQI value:", r.json()["data"]["aqi"])
```

---

### PHASE 1 — aqi_service.py (15 min)

Based exactly on your existing `fetch_aqi` pattern.
Use `AQICN_API_KEY` from env (matches your `.env` variable name).
URL pattern: `https://api.waqi.info/feed/{city}/?token={AQICN_API_KEY}`

**AQI Classification function (keep your existing logic):**
```python
def classify_aqi(aqi: int) -> str:
    """Classify AQI into standard level string."""
    if aqi <= 50:   return "good"
    if aqi <= 100:  return "moderate"
    if aqi <= 150:  return "unhealthy_sensitive"
    if aqi <= 200:  return "unhealthy"
    if aqi <= 300:  return "very_unhealthy"
    return "hazardous"
```

**Two functions to implement:**

```python
def get_city_aqi(city: str) -> dict | None:
    """
    Fetch live AQI for a city using WAQI API.
    URL: https://api.waqi.info/feed/{city}/?token={AQICN_API_KEY}
    Returns parsed dict or None on failure. Never raises.
    """

def get_nearest_aqi(lat: float, lon: float) -> dict | None:
    """
    Fetch AQI for nearest station to coordinates.
    URL: https://api.waqi.info/feed/geo:{lat};{lon}/?token={AQICN_API_KEY}
    Returns parsed dict or None on failure. Never raises.
    """
```

**Return dict shape (same for both functions):**
```python
{
    "aqi":        178,           # int — the AQI value
    "level":      "unhealthy",   # str — from classify_aqi()
    "city":       "Hyderabad",   # str — from data["data"]["city"]["name"]
    "station":    "US Consulate",
    "dominant":   "pm25",        # str — data["data"]["dominentpol"]
    "pm25":       74.5,          # float | None
    "pm10":       92.0,          # float | None
    "no2":        18.3,          # float | None
    "o3":         44.1,          # float | None
    "updated_at": "2026-03-20 10:00:00",
    "lat":        17.385,        # float | None — from data["data"]["city"]["geo"]
    "lon":        78.486,        # float | None
}
```

WAQI field paths:
```python
data["data"]["aqi"]                        # AQI int
data["data"]["city"]["name"]               # city name string
data["data"]["dominentpol"]                # dominant pollutant
data["data"]["iaqi"]["pm25"]["v"]          # PM2.5 value (use .get() chains)
data["data"]["city"]["geo"][0]             # latitude
data["data"]["city"]["geo"][1]             # longitude
data["data"]["time"]["s"]                  # timestamp string
```

Always use `.get()` chains with fallbacks. WAQI response schema varies by station.
Use `requests.get(url, timeout=10)` — sync, matching your existing pattern.
Check `data.get("status") == "ok"` before reading any field.
Log failures with `print(f"[AQIService] Error for {city}: {e}")`, return `None`.

---

### PHASE 2 — forecast_service.py (20 min)

Uses `openmeteo-requests` SDK with caching and auto-retry.
Makes two API calls: weather + air quality.
Returns 24-hour hourly summary + best outdoor window.

**Module-level setup:**
```python
import openmeteo_requests, requests_cache, pandas as pd
from retry_requests import retry

cache_session = requests_cache.CachedSession('.cache', expire_after=3600)
retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
om = openmeteo_requests.Client(session=retry_session)
```

**One function:**
```python
def get_24h_forecast(lat: float, lon: float) -> dict:
    """
    Fetch 24-hour hourly weather + air quality forecast via OpenMeteo.
    Free API — no key needed. Returns dict with hourly_summary and
    best_outdoor_window. Never raises — returns safe defaults on failure.
    """
```

**Two OpenMeteo calls inside:**

Weather endpoint:
```python
om.weather_api("https://api.open-meteo.com/v1/forecast", params={
    "latitude": lat, "longitude": lon,
    "hourly": ["temperature_2m", "wind_speed_10m",
               "precipitation", "relative_humidity_2m"],
    "timezone": "Asia/Kolkata",
    "forecast_days": 2,
})[0]
```

Air quality endpoint:
```python
om.weather_api("https://air-quality-api.open-meteo.com/v1/air-quality", params={
    "latitude": lat, "longitude": lon,
    "hourly": ["pm2_5", "pm10", "ozone", "nitrogen_dioxide"],
    "timezone": "Asia/Kolkata",
    "forecast_days": 2,
})[0]
```

**Build DataFrame, return this shape:**
```python
{
    "best_outdoor_window": "02:30 PM",   # lowest PM2.5 between 6am–8pm
    "best_window_pm25":    58.2,
    "hourly_summary": [                  # every 2 hours, next 24hr
        {"hour": "10 AM", "pm25": 74.1, "wind": 12.3, "rain_mm": 0.0, "temp_c": 28.4},
        {"hour": "12 PM", "pm25": 68.5, "wind": 15.1, "rain_mm": 0.0, "temp_c": 31.2},
    ]
}
```

Best window logic:
```python
daylight = df[(df["time"].dt.hour >= 6) & (df["time"].dt.hour <= 20)]
best_row  = daylight.loc[daylight["pm25"].idxmin()]
best_window = best_row["time"].strftime("%I:%M %p")
```

On failure return:
```python
{"best_outdoor_window": None, "best_window_pm25": None, "hourly_summary": []}
```

---

### PHASE 3 — models.py (5 min)

```python
from pydantic import BaseModel
from typing import Optional

class CitizenRequest(BaseModel):
    city: str
    persona: str   # adult | child | elderly | asthma | athlete

class SchoolRequest(BaseModel):
    school_name: str
    city: str
    activity: str         # recess | sports_day | nature_walk | assembly | pe_class
    planned_time: str     # "10:30 AM"
    grade: str            # primary | middle | high

class CommuteRequest(BaseModel):
    origin_city: str
    destination_city: str
    departure_time: str   # "8:00 AM"
    transport_mode: str   # walking | cycling | two_wheeler | car | metro | bus
    duration_minutes: int = 30
```

---

### PHASE 4 — prompt_builder.py (25 min)

Three functions. Each returns a complete string to pass to Gemini.
All inject real numbers from AQI + forecast dicts.
All end with: `"Return ONLY valid JSON. No markdown. No explanation."`

**build_citizen_prompt(aqi: dict, forecast: dict, persona: str) → str**

Inject into prompt: AQI value, level, PM2.5, PM10, dominant pollutant,
best_outdoor_window, best_window_pm25, persona health context,
first 6 entries of hourly_summary.

Required output JSON schema:
```json
{
  "alert_level": "green | yellow | orange | red | purple",
  "aqi_category": "Good | Moderate | Unhealthy for Sensitive | Unhealthy | Very Unhealthy | Hazardous",
  "health_risk": "One sentence tailored to the persona",
  "immediate_advice": ["Tip 1", "Tip 2", "Tip 3"],
  "best_outdoor_window": "2:30 PM",
  "best_window_reason": "PM2.5 drops to 58 due to afternoon winds",
  "mask_required": true,
  "mask_type": "N95 | surgical | cloth | none",
  "indoor_tip": "Specific indoor air quality tip"
}
```

**build_school_prompt(aqi: dict, forecast: dict, school_req: dict) → str**

Inject: AQI value, PM2.5 at planned_time (match hour from hourly_summary),
best_outdoor_window, school_name, activity, grade.

Required output JSON schema:
```json
{
  "recommendation": "safe | postpone | cancel",
  "alert_level": "green | yellow | orange | red | purple",
  "reason": "AQI is 178 at 10:30 AM. PM2.5 forecast = 74 μg/m³.",
  "recommended_time": "2:30 PM",
  "recommended_time_pm25": 58.2,
  "parent_alert_message": "Dear Parents, due to poor air quality (AQI 178) at DPS Hyderabad, outdoor Sports Day has been rescheduled to 2:30 PM when AQI improves to 92. — School Administration",
  "indoor_alternative": "Move activity to gymnasium or school hall",
  "protective_measures": ["Keep children indoors until 2 PM", "Ensure hydration"],
  "recovery_expected_by": "2:00 PM based on wind forecast"
}
```

`parent_alert_message` must include: school name, activity, AQI value, rescheduled time.
Written in formal English suitable for WhatsApp/email to parents.

**build_commute_prompt(origin_aqi: dict, dest_aqi: dict, forecast: dict, req: dict) → str**

Inject: AQI at both origin and destination, transport_mode, departure_time,
duration_minutes, first 4 hourly entries, best_outdoor_window.
Note in prompt: cyclists/two-wheeler riders breathe ~3× more pollution than car occupants.

Required output JSON schema:
```json
{
  "route_risk": "low | medium | high | very_high",
  "risk_reason": "PM2.5 at 74 μg/m³ on two-wheeler with no cabin filtration",
  "best_departure_time": "7:00 AM",
  "best_departure_pm25": 48.3,
  "estimated_exposure_μgm3": 74.1,
  "mask_required": true,
  "mask_type": "N95 | surgical | cloth | none",
  "transport_advice": "Specific advice for their transport mode",
  "protection_tips": ["Tip 1", "Tip 2", "Tip 3"],
  "alternative_mode": "Metro — filtered air reduces exposure by ~70%",
  "avoid_peak_hour_reason": "Why their current time is risky"
}
```

---

### PHASE 5 — gemini_service.py (15 min)

Configure once at module level. Three async functions, one per feature.
All use `response_mime_type="application/json"`, `temperature=0.2`.
All enable `tools="google_search_retrieval"`.

```python
import google.generativeai as genai
import os, json
from dotenv import load_dotenv
from prompt_builder import build_citizen_prompt, build_school_prompt, build_commute_prompt

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

GENERATION_CONFIG = genai.GenerationConfig(
    response_mime_type="application/json",
    temperature=0.2,
    max_output_tokens=1500,
)

def _get_model() -> genai.GenerativeModel:
    return genai.GenerativeModel(
        model_name=os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp"),
        generation_config=GENERATION_CONFIG,
        tools="google_search_retrieval",
    )

def _parse(response) -> dict | None:
    """Strip markdown fences and parse JSON from Gemini response."""
    try:
        raw = response.text.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:-1]).strip()
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"[GeminiService] JSON parse error: {e}")
        return None

async def get_citizen_advice(aqi: dict, forecast: dict, persona: str) -> dict | None: ...
async def get_school_recommendation(aqi: dict, forecast: dict, school_req: dict) -> dict | None: ...
async def get_commute_plan(origin_aqi: dict, dest_aqi: dict, forecast: dict, req: dict) -> dict | None: ...
```

Each function: build prompt → call `_get_model().generate_content(prompt)` →
return `_parse(response)`. Catch all exceptions, log `[GeminiService]`, return `None`.

---

### PHASE 6 — main.py (20 min)

```
GET  /             → index.html (Jinja2)
POST /api/citizen  → CitizenRequest → JSON
POST /api/school   → SchoolRequest  → JSON
POST /api/commute  → CommuteRequest → JSON
GET  /health       → {"status": "ok"}
```

Route pattern (same for all three):
```python
@app.post("/api/citizen")
async def citizen_endpoint(req: CitizenRequest):
    # Step 1: WAQI — sync call wrapped in executor to avoid blocking event loop
    import asyncio
    loop = asyncio.get_event_loop()
    aqi = await loop.run_in_executor(None, get_city_aqi, req.city)

    if not aqi:
        raise HTTPException(404,
            detail=f"No AQI data for '{req.city}'. Try: hyderabad, delhi, mumbai, bangalore")

    lat = aqi.get("lat") or 17.385
    lon = aqi.get("lon") or 78.486

    # Step 2: OpenMeteo forecast (sync SDK, also run in executor)
    forecast = await loop.run_in_executor(None, get_24h_forecast, lat, lon)

    # Step 3: Gemini
    advice = await get_citizen_advice(aqi, forecast, req.persona)
    if not advice:
        raise HTTPException(503, detail="AI analysis unavailable. Please try again.")

    return JSONResponse({"aqi": aqi, "forecast": forecast, "advice": advice})
```

> Important: `requests` (used by WAQI) and `openmeteo-requests` are sync libraries.
> Wrap them in `loop.run_in_executor(None, fn, *args)` inside async FastAPI routes
> to avoid blocking the event loop.

For `/api/commute`: fetch BOTH `get_city_aqi(origin)` and `get_city_aqi(destination)`
using `asyncio.gather()` for parallel fetching:
```python
origin_aqi, dest_aqi = await asyncio.gather(
    loop.run_in_executor(None, get_city_aqi, req.origin_city),
    loop.run_in_executor(None, get_city_aqi, req.destination_city),
)
```

---

### PHASE 7 — Frontend UI (30 min)

Single HTML page (`templates/index.html`) + `static/style.css` + `static/app.js`.
Agent decides visual design. Must follow structural rules in INSTRUCTIONS.md.

**Header:** AirSense | "Your Air. Your Plan. Your Safety." | "✦ Powered by Gemini"

**Three tabs:** Citizen | School | Commute

**Tab 1 — Citizen:**
- Inputs: city (text), persona (dropdown)
- AQI circular gauge + color band + category text
- Cards: health risk, advice list, best outdoor window, mask type
- Demo: city="hyderabad", persona="child"

**Tab 2 — School:**
- Inputs: school name, city, activity, planned time, grade
- Full-width verdict banner: Safe (green) / Postpone (orange) / Cancel (red)
- Recommended safer time + indoor alternative
- Parent alert textarea (pre-filled by Gemini) + "📋 Copy Alert" button
- Demo: DPS Hyderabad, sports_day, 10:30 AM, primary

**Tab 3 — Commute:**
- Inputs: origin, destination, departure time, transport mode, duration
- Route risk badge + best departure time recommendation
- Protection tips list + mask indicator
- Google Maps iframe embed
- Demo: hyderabad → secunderabad, 8:00 AM, two_wheeler

**AQI color scale (use everywhere consistently):**
```
≤50   → Green  #00BFA5  ✅  Good
51-100  → Yellow #F9AB00  🟡  Moderate
101-150 → Orange #FF6D00  ⚠️  Unhealthy for Sensitive
151-200 → Red    #D93025  🔴  Unhealthy
>200   → Purple #6A1B9A  🚨  Very Unhealthy / Hazardous
```

---

### PHASE 8 — Run & Test (5 min)

```bash
python main.py
# App at: http://localhost:8000

# Test WAQI integration
curl -X POST http://localhost:8000/api/citizen \
  -H "Content-Type: application/json" \
  -d '{"city": "hyderabad", "persona": "child"}'

# Test school feature
curl -X POST http://localhost:8000/api/school \
  -H "Content-Type: application/json" \
  -d '{"school_name":"DPS Hyderabad","city":"hyderabad","activity":"sports_day","planned_time":"10:30 AM","grade":"primary"}'

# Test commute
curl -X POST http://localhost:8000/api/commute \
  -H "Content-Type: application/json" \
  -d '{"origin_city":"hyderabad","destination_city":"secunderabad","departure_time":"8:00 AM","transport_mode":"two_wheeler","duration_minutes":25}'

# Health check
curl http://localhost:8000/health
```

---

## 🧪 Evaluation Criteria

| Criterion | Implementation |
|---|---|
| **Code Quality** | Type hints + docstrings on all functions, one responsibility per file, Pydantic models |
| **Security** | `.env` for all keys, Pydantic validates inputs, no raw exceptions to frontend, `AQICN_API_KEY` never sent to browser |
| **Efficiency** | WAQI + OpenMeteo run in executor (non-blocking), OpenMeteo cached 1hr, parallel origin+dest AQI fetch with `asyncio.gather()`, single Gemini call per feature |
| **Testing** | 3 demo scenarios (real API calls), `/health` endpoint, 4 curl commands in README |
| **Accessibility** | ARIA labels, keyboard tab navigation, AQI shown as color + emoji + text, `role="status"` on loading, `aria-live` on results |
| **Problem Statement** | Unstructured inputs → verified structured JSON → life-saving advice for 3 user types |
| **Google Services** | Gemini 2.0 Flash + Search Grounding + Maps embed + Google Fonts |

---

## ✅ Pre-Submission Checklist

- [ ] `python main.py` starts with zero errors
- [ ] `/health` returns `{"status": "ok"}`
- [ ] WAQI returns live AQI for "hyderabad" (verify AQI number is real)
- [ ] All 3 API endpoints return complete JSON
- [ ] School endpoint `parent_alert_message` is non-empty
- [ ] Commute endpoint `best_departure_time` is non-null
- [ ] 3 demo buttons trigger real API calls and render results
- [ ] No API keys in `.py`, `.html`, or `.js` files
- [ ] README.md complete

---

*MVP.md v4.0 — AirSense — PromptWars Hyderabad, March 20, 2026*
*WAQI URL: https://api.waqi.info/feed/{city}/?token={AQICN_API_KEY}*
