# INSTRUCTIONS.md — Agent Implementation Rules
# Project: AirSense | Python FastAPI + Gemini + WAQI (AQICN) + OpenMeteo

> READ THIS ENTIRE FILE BEFORE WRITING ANY CODE.
> Every rule maps to an evaluation criterion.
> Deviation = lower score. Follow the execution order in Rule 17.

---

## 🧠 What You Are Building

AirSense — three AQI features in one Python app:
- Feature 1: Citizen AQI dashboard with Gemini health advice
- Feature 2: School safety tool with auto-generated parent alert
- Feature 3: Clean commute planner with low-pollution routing

All three share one FastAPI backend. All call WAQI for live AQI,
OpenMeteo for 24hr forecast, and Gemini for structured advice.

---

## RULE 1 — Exact Environment Variable Names

These are the variable names already in the `.env` file.
Use them EXACTLY — no renaming, no aliases.

```python
# Load at top of every service file
import os
from dotenv import load_dotenv
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")   # Gemini API
AQICN_API_KEY  = os.getenv("AQICN_API_KEY")    # WAQI/AQICN token
GEMINI_MODEL   = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")
```

Never hardcode values. Never use different variable names.
`AQICN_API_KEY` is the token — it goes in the WAQI URL only on the server side.

---

## RULE 2 — WAQI API — Exact URL Pattern

Use this URL pattern exactly as shown in the existing codebase:

```python
# City lookup
url = f"https://api.waqi.info/feed/{city}/?token={AQICN_API_KEY}"

# Geo lookup (nearest station)
url = f"https://api.waqi.info/feed/geo:{lat};{lon}/?token={AQICN_API_KEY}"
```

Use `requests.get(url, timeout=10)` — sync, exactly matching the existing code.
Do NOT switch to `httpx` for WAQI calls.
Do NOT use the geo lookup URL format with a `@` — use `geo:lat;lon` format.

Check status before reading:
```python
data = response.json()
if data.get("status") != "ok":
    print(f"[AQIService] WAQI returned non-ok status for {city}")
    return None
```

Field access paths (use `.get()` with fallbacks everywhere):
```python
aqi_value  = int(data["data"]["aqi"])
city_name  = data["data"].get("city", {}).get("name", city)
dominant   = data["data"].get("dominentpol", "pm25")
pm25       = data["data"].get("iaqi", {}).get("pm25", {}).get("v")
pm10       = data["data"].get("iaqi", {}).get("pm10", {}).get("v")
no2        = data["data"].get("iaqi", {}).get("no2",  {}).get("v")
o3         = data["data"].get("iaqi", {}).get("o3",   {}).get("v")
updated_at = data["data"].get("time", {}).get("s", "")
geo        = data["data"].get("city", {}).get("geo", [None, None])
lat        = geo[0]
lon        = geo[1]
```

---

## RULE 3 — AQI Classification Function

Keep this exact function. It must be in `aqi_service.py`:

```python
def classify_aqi(aqi: int) -> str:
    """Classify AQI integer into standard level string."""
    if aqi <= 50:  return "good"
    if aqi <= 100: return "moderate"
    if aqi <= 150: return "unhealthy_sensitive"
    if aqi <= 200: return "unhealthy"
    if aqi <= 300: return "very_unhealthy"
    return "hazardous"
```

This maps to these display labels and colors in the frontend:
```javascript
const LEVEL_CONFIG = {
  good:                 { label: "Good",                       color: "#00BFA5", emoji: "✅" },
  moderate:             { label: "Moderate",                   color: "#F9AB00", emoji: "🟡" },
  unhealthy_sensitive:  { label: "Unhealthy for Sensitive",    color: "#FF6D00", emoji: "⚠️" },
  unhealthy:            { label: "Unhealthy",                  color: "#D93025", emoji: "🔴" },
  very_unhealthy:       { label: "Very Unhealthy",             color: "#6A1B9A", emoji: "🚨" },
  hazardous:            { label: "Hazardous",                  color: "#7E0023", emoji: "☠️" },
};
```

---

## RULE 4 — aqi_service.py Complete Spec

```python
import os, requests
from dotenv import load_dotenv

load_dotenv()
AQICN_API_KEY = os.getenv("AQICN_API_KEY")
WAQI_BASE     = "https://api.waqi.info/feed"


def classify_aqi(aqi: int) -> str:
    """Classify AQI integer into level string."""
    # (as above)


def _parse_waqi_response(data: dict, fallback_city: str) -> dict:
    """
    Parse WAQI API response dict into clean AirSense format.
    Uses .get() with fallbacks for every field — WAQI schema varies by station.
    """
    d   = data["data"]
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
        data     = response.json()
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
        data     = response.json()
        if data.get("status") != "ok":
            print(f"[AQIService] Non-ok status for geo: {lat},{lon}")
            return None
        return _parse_waqi_response(data, f"{lat},{lon}")
    except Exception as e:
        print(f"[AQIService] Error fetching geo {lat},{lon}: {e}")
        return None
```

---

## RULE 5 — forecast_service.py Complete Spec

```python
import openmeteo_requests
import requests_cache
import pandas as pd
from retry_requests import retry

# Module-level client (shared, cached)
_cache   = requests_cache.CachedSession('.cache', expire_after=3600)
_retry   = retry(_cache, retries=5, backoff_factor=0.2)
om       = openmeteo_requests.Client(session=_retry)

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AQ_URL      = "https://air-quality-api.open-meteo.com/v1/air-quality"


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

        # Best outdoor window: lowest PM2.5 during daylight hours
        daylight    = df[(df["time"].dt.hour >= 6) & (df["time"].dt.hour <= 20)]
        best_row    = daylight.loc[daylight["pm25"].idxmin()]
        best_window = best_row["time"].strftime("%I:%M %p")
        best_pm25   = round(float(best_row["pm25"]), 1)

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
        return _safe_default
```

---

## RULE 6 — Async / Sync Handling in FastAPI Routes

`requests` (WAQI) and `openmeteo-requests` are SYNCHRONOUS libraries.
FastAPI routes are ASYNC. Never call sync functions directly inside `async def` —
it blocks the event loop.

**Correct pattern — wrap sync calls in executor:**

```python
import asyncio

@app.post("/api/citizen")
async def citizen_endpoint(req: CitizenRequest):
    loop = asyncio.get_event_loop()

    # Sync WAQI call → run in thread pool
    aqi = await loop.run_in_executor(None, get_city_aqi, req.city)
    if not aqi:
        raise HTTPException(404,
            detail=f"No AQI data for '{req.city}'. Try: hyderabad, delhi, mumbai")

    lat = aqi.get("lat") or 17.385
    lon = aqi.get("lon") or 78.486

    # Sync OpenMeteo call → run in thread pool
    forecast = await loop.run_in_executor(None, get_24h_forecast, lat, lon)

    # Async Gemini call → await directly
    advice = await get_citizen_advice(aqi, forecast, req.persona)
    if not advice:
        raise HTTPException(503, detail="AI analysis unavailable. Please try again.")

    return JSONResponse({"aqi": aqi, "forecast": forecast, "advice": advice})
```

**For commute — fetch both cities in PARALLEL:**
```python
loop = asyncio.get_event_loop()
origin_aqi, dest_aqi = await asyncio.gather(
    loop.run_in_executor(None, get_city_aqi, req.origin_city),
    loop.run_in_executor(None, get_city_aqi, req.destination_city),
)
```

This pattern applies to ALL three routes. Never skip the executor.

---

## RULE 7 — models.py — Exact Field Names

These field names are used by FastAPI routes AND referenced in prompt_builder.py.
Do not rename them.

```python
from pydantic import BaseModel
from typing import Optional

class CitizenRequest(BaseModel):
    city: str
    persona: str          # adult | child | elderly | asthma | athlete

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

## RULE 8 — prompt_builder.py — Data Injection Rules

All three prompts must inject REAL numbers from the data dicts.
Vague summaries like "air quality is poor" are NOT acceptable.
Use f-strings to embed actual values.

**Citizen prompt must include:**
```python
f"""
Current AQI: {aqi['aqi']} ({aqi['level'].replace('_', ' ').title()})
Dominant pollutant: {aqi['dominant']}
PM2.5: {aqi.get('pm25', 'N/A')} μg/m³
PM10:  {aqi.get('pm10', 'N/A')} μg/m³
Best outdoor window today: {forecast['best_outdoor_window']} (PM2.5 = {forecast['best_window_pm25']})
Persona: {persona}
Next 12 hours: {forecast['hourly_summary'][:6]}
"""
```

**School prompt must include:**
- planned_time matched to nearest hour in hourly_summary
- school_name, activity, grade embedded in prompt
- best_outdoor_window as the recommended reschedule time
- Note that primary school children are more vulnerable than adults

**Commute prompt must include:**
- Origin AQI and destination AQI both embedded
- transport_mode with relevant exposure context:
  - walking/cycling: breathes 3× more pollution, no shelter
  - two_wheeler: open cabin, higher exposure than car
  - car: cabin provides ~30% reduction
  - metro/bus: filtered/enclosed, lower exposure
- departure_time matched to nearest hourly_summary entry

**All prompts must end with:**
```python
"\n\nReturn ONLY valid JSON matching the schema above. No markdown. No explanation. No preamble."
```

---

## RULE 9 — gemini_service.py — Complete Spec

```python
import google.generativeai as genai
import os, json
from dotenv import load_dotenv
from prompt_builder import (
    build_citizen_prompt,
    build_school_prompt,
    build_commute_prompt,
)

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

GENERATION_CONFIG = genai.GenerationConfig(
    response_mime_type="application/json",
    temperature=0.2,
    max_output_tokens=1500,
)


def _get_model() -> genai.GenerativeModel:
    """Return configured Gemini model with Google Search Grounding."""
    return genai.GenerativeModel(
        model_name=os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp"),
        generation_config=GENERATION_CONFIG,
        tools="google_search_retrieval",
    )


def _parse(response) -> dict | None:
    """Safely parse JSON from Gemini response. Strips markdown fences."""
    try:
        raw = response.text.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw   = "\n".join(lines[1:-1]).strip()
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"[GeminiService] JSON parse error: {e} | snippet: {raw[:150]}")
        return None


async def get_citizen_advice(
    aqi: dict, forecast: dict, persona: str
) -> dict | None:
    """Generate personalised health advice for a citizen based on live AQI."""
    try:
        prompt   = build_citizen_prompt(aqi, forecast, persona)
        response = _get_model().generate_content(prompt)
        return _parse(response)
    except Exception as e:
        print(f"[GeminiService] Citizen advice error: {e}")
        return None


async def get_school_recommendation(
    aqi: dict, forecast: dict, school_req: dict
) -> dict | None:
    """Generate school outdoor activity safety recommendation."""
    try:
        prompt   = build_school_prompt(aqi, forecast, school_req)
        response = _get_model().generate_content(prompt)
        return _parse(response)
    except Exception as e:
        print(f"[GeminiService] School recommendation error: {e}")
        return None


async def get_commute_plan(
    origin_aqi: dict, dest_aqi: dict, forecast: dict, req: dict
) -> dict | None:
    """Generate low-pollution commute plan between two cities."""
    try:
        prompt   = build_commute_prompt(origin_aqi, dest_aqi, forecast, req)
        response = _get_model().generate_content(prompt)
        return _parse(response)
    except Exception as e:
        print(f"[GeminiService] Commute plan error: {e}")
        return None
```

---

## RULE 10 — main.py — Error Response Rules

Never expose Python internals to the frontend.

```python
# ❌ Wrong — leaks internal errors
return {"error": str(e), "type": type(e).__name__}

# ✅ Correct — user-friendly HTTPException
raise HTTPException(status_code=404,
    detail="No AQI data found for that city. Try: hyderabad, delhi, mumbai, bangalore")

raise HTTPException(status_code=503,
    detail="AI analysis temporarily unavailable. Please try again in a moment.")
```

HTTP status codes to use:
- `404` — city not found in WAQI database
- `503` — Gemini returned None (API issue)
- `422` — Pydantic validation failure (automatic, don't handle manually)

---

## RULE 11 — CSS Rules

### Required CSS variables:
```css
:root {
  --primary:    #1A73E8;
  --surface:    #FFFFFF;
  --bg:         #F8F9FA;
  --border:     #DADCE0;
  --text:       #202124;
  --text-muted: #5F6368;
  --font:       'Inter', -apple-system, sans-serif;
  --radius:     12px;
  --radius-lg:  20px;
  --radius-full:9999px;
}
```

### AQI level classes (match classify_aqi() output):
```css
.level-good                { background: #00BFA5; color: #fff; }
.level-moderate            { background: #F9AB00; color: #202124; }
.level-unhealthy-sensitive { background: #FF6D00; color: #fff; }
.level-unhealthy           { background: #D93025; color: #fff; }
.level-very-unhealthy      { background: #6A1B9A; color: #fff; }
.level-hazardous           { background: #7E0023; color: #fff; }
```

### Verdict banner classes (school feature):
```css
.verdict-safe     { background: #00BFA5; color: #fff; }
.verdict-postpone { background: #FF6D00; color: #fff; }
.verdict-cancel   { background: #D93025; color: #fff; }
```

### Required animations:
```css
@keyframes slideInUp {
  from { opacity: 0; transform: translateY(20px); }
  to   { opacity: 1; transform: translateY(0); }
}
.result-card { animation: slideInUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) both; }
.result-card:nth-child(1) { animation-delay: 0.00s; }
.result-card:nth-child(2) { animation-delay: 0.08s; }
.result-card:nth-child(3) { animation-delay: 0.16s; }
.result-card:nth-child(4) { animation-delay: 0.24s; }

@keyframes pulse {
  0%, 100% { opacity: 0.4; transform: scale(1); }
  50%       { opacity: 1;   transform: scale(1.3); }
}
.pulse-dot { width:8px; height:8px; border-radius:50%;
             background: var(--primary);
             animation: pulse 1.4s ease-in-out infinite; }

:focus-visible {
  outline: 3px solid var(--primary);
  outline-offset: 2px;
  border-radius: 4px;
}
```

---

## RULE 12 — app.js Rules

### Fetch pattern (use for all 3 features):
```javascript
async function callAPI(endpoint, body, featureId) {
  if (window[`${featureId}Loading`]) return;
  window[`${featureId}Loading`] = true;

  showLoading(featureId);
  hideError(featureId);
  hideResults(featureId);

  try {
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    const data = await res.json();

    if (!res.ok) {
      showError(featureId, data.detail || 'Something went wrong. Please try again.');
      return;
    }

    renderResults(featureId, data);

  } catch {
    showError(featureId, 'Network error. Check your connection and try again.');
  } finally {
    window[`${featureId}Loading`] = false;
    hideLoading(featureId);
  }
}
```

### Loading messages per feature:
```javascript
const LOADING_MSGS = {
  citizen: [
    '🌿 Fetching live AQI data...',
    '📊 Analysing 24-hour forecast...',
    '🔍 Running Gemini health analysis...',
    '✅ Building your air report...',
  ],
  school: [
    '🏫 Checking live AQI for your school...',
    '📅 Analysing activity time window...',
    '🔍 Gemini evaluating safety conditions...',
    '📋 Generating parent alert message...',
  ],
  commute: [
    '🗺️ Fetching AQI along your route...',
    '📊 Checking pollution forecast...',
    '🔍 Gemini planning your safest commute...',
    '🛵 Finalising route recommendations...',
  ],
};
```

### AQI level mapping (drives ALL colors in the UI):
```javascript
const LEVEL_CONFIG = {
  good:                { label: 'Good',                     color: '#00BFA5', emoji: '✅' },
  moderate:            { label: 'Moderate',                 color: '#F9AB00', emoji: '🟡' },
  unhealthy_sensitive: { label: 'Unhealthy for Sensitive',  color: '#FF6D00', emoji: '⚠️' },
  unhealthy:           { label: 'Unhealthy',                color: '#D93025', emoji: '🔴' },
  very_unhealthy:      { label: 'Very Unhealthy',           color: '#6A1B9A', emoji: '🚨' },
  hazardous:           { label: 'Hazardous',                color: '#7E0023', emoji: '☠️' },
};
```

The `level` field from the API response is one of these keys.
Use `LEVEL_CONFIG[data.aqi.level]` to get the right color/emoji/label everywhere.

### DOM safety — never use innerHTML with API strings:
```javascript
// ❌ XSS risk
el.innerHTML = `<p>${data.advice.health_risk}</p>`;

// ✅ Safe
const p = document.createElement('p');
p.textContent = data.advice.health_risk;
el.appendChild(p);
```

Only use `innerHTML` for your own static HTML strings (icons, structural tags).

### Copy parent alert button:
```javascript
async function copyParentAlert() {
  const text = document.getElementById('parentAlertText').value;
  try {
    await navigator.clipboard.writeText(text);
    const btn = document.getElementById('copyBtn');
    btn.textContent = '✅ Copied!';
    setTimeout(() => btn.textContent = '📋 Copy Alert', 2000);
  } catch {
    document.getElementById('parentAlertText').select();
    document.execCommand('copy');   // Fallback for older browsers
  }
}
```

### Google Maps embed (commute tab):
```javascript
function showCommuteMap(origin, destination) {
  const q   = encodeURIComponent(`${origin} to ${destination}, India`);
  const div = document.getElementById('commuteMap');
  div.innerHTML = `
    <iframe
      title="Commute route from ${origin} to ${destination}"
      src="https://www.google.com/maps?q=${q}&output=embed"
      width="100%" height="220"
      style="border:0; border-radius:12px; margin-top:16px;"
      allowfullscreen loading="lazy">
    </iframe>`;
}
```

### Demo presets (pre-fill and auto-submit):
```javascript
const DEMOS = {
  citizen: { city: 'hyderabad', persona: 'child' },
  school: {
    school_name: 'DPS Hyderabad', city: 'hyderabad',
    activity: 'sports_day', planned_time: '10:30 AM', grade: 'primary',
  },
  commute: {
    origin_city: 'hyderabad', destination_city: 'secunderabad',
    departure_time: '8:00 AM', transport_mode: 'two_wheeler', duration_minutes: 25,
  },
};

function loadDemo(feature) {
  const demo = DEMOS[feature];
  Object.entries(demo).forEach(([key, val]) => {
    const el = document.getElementById(key);
    if (el) el.value = val;
  });
  // Auto-submit after filling
  document.getElementById(`${feature}Btn`).click();
}
```

---

## RULE 13 — Accessibility Requirements

**Every input must have a label:**
```html
<label for="citizenCity">City name</label>
<input id="citizenCity" type="text"
       aria-label="Enter city name for AQI check"
       placeholder="e.g. hyderabad, delhi, mumbai">
```

**Every submit button:**
```html
<button id="citizenBtn" aria-label="Get air quality report for my city">
  🔍 Get My Air Report
</button>
```

**Loading state:**
```html
<div id="citizenLoading" role="status" aria-live="polite" style="display:none">
  <span class="pulse-dot"></span>
  <span id="citizenLoadingMsg">Fetching live AQI data...</span>
</div>
```

**Results region:**
```html
<section id="citizenResults" role="region"
         aria-label="AQI analysis results" aria-live="polite">
</section>
```

**Tab navigation:**
```html
<div role="tablist" aria-label="AirSense features">
  <button role="tab" id="tab-citizen" aria-selected="true"
          aria-controls="panel-citizen">Citizen</button>
  <button role="tab" id="tab-school"  aria-selected="false"
          aria-controls="panel-school">School</button>
  <button role="tab" id="tab-commute" aria-selected="false"
          aria-controls="panel-commute">Commute</button>
</div>
<div id="panel-citizen" role="tabpanel" aria-labelledby="tab-citizen">...</div>
<div id="panel-school"  role="tabpanel" aria-labelledby="tab-school" hidden>...</div>
<div id="panel-commute" role="tabpanel" aria-labelledby="tab-commute" hidden>...</div>
```

AQI level ALWAYS shown as: **color + emoji + text label**. Never color alone.

---

## RULE 14 — Google Fonts Import (Required)

First lines inside `<head>` in index.html:
```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap"
      rel="stylesheet">
```

Apply to body:
```css
body { font-family: var(--font); }
```

---

## RULE 15 — README.md Template

```markdown
# AirSense — Hyper-Local AQI Intelligence Platform

AirSense bridges unstructured human intent (city names, activity schedules, commute routes)
with complex air quality systems (live WAQI sensors + OpenMeteo 24hr forecasts) to deliver
life-saving, Gemini-powered advice for citizens, teachers, and commuters.

## Setup
pip install -r requirements.txt
# Add GEMINI_API_KEY and AQICN_API_KEY to .env
python main.py
# Visit http://localhost:8000

## API Endpoints
POST /api/citizen  — Personalised AQI health advice
POST /api/school   — School activity safety + parent alert generator
POST /api/commute  — Low-pollution commute plan
GET  /health       — Service liveness check

## Test Commands
curl -X POST http://localhost:8000/api/citizen \
  -H "Content-Type: application/json" \
  -d '{"city":"hyderabad","persona":"child"}'

curl -X POST http://localhost:8000/api/school \
  -H "Content-Type: application/json" \
  -d '{"school_name":"DPS Hyderabad","city":"hyderabad","activity":"sports_day","planned_time":"10:30 AM","grade":"primary"}'

curl -X POST http://localhost:8000/api/commute \
  -H "Content-Type: application/json" \
  -d '{"origin_city":"hyderabad","destination_city":"secunderabad","departure_time":"8:00 AM","transport_mode":"two_wheeler","duration_minutes":25}'

## Tech Stack
Python 3.11 · FastAPI · Gemini 2.0 Flash · Google Search Grounding ·
WAQI/AQICN Real-time AQI · OpenMeteo Air Quality Forecast · Google Maps

## Built at PromptWars Hyderabad, March 2026
```

---

## RULE 16 — Security Checklist

- [ ] `AQICN_API_KEY` only used server-side in `aqi_service.py` — never in JS/HTML
- [ ] `GEMINI_API_KEY` only in `gemini_service.py` — never in JS/HTML
- [ ] `.env` is in `.gitignore`
- [ ] Pydantic models validate all inputs automatically
- [ ] All HTTPExceptions use friendly `detail` strings — no internal messages
- [ ] No `eval()`, no `exec()`, no `shell=True` anywhere
- [ ] DOM injection uses `textContent` for API data, never `innerHTML`

---

## RULE 17 — Execution Order (26 Steps — Follow Exactly)

```
Step  1  Read MVP.md fully
Step  2  Read INSTRUCTIONS.md fully (this file)
Step  3  Create all files and folders (empty)
Step  4  Write requirements.txt
Step  5  Write .env (placeholder values — user fills real keys)
Step  6  Write models.py (3 Pydantic models, exact field names from Rule 7)
Step  7  Write aqi_service.py (full code from Rule 4)
Step  8  Write forecast_service.py (full code from Rule 5)
Step  9  Write prompt_builder.py (3 functions, inject real numbers per Rule 8)
Step 10  Write gemini_service.py (full code from Rule 9)
Step 11  Write main.py (3 routes + /health, executor pattern from Rule 6)
Step 12  Run: python main.py — fix any import or syntax errors
Step 13  curl /health — verify {"status": "ok"}
Step 14  curl /api/citizen with hyderabad+child — verify all JSON fields present
Step 15  curl /api/school with DPS Hyderabad demo — verify parent_alert_message non-empty
Step 16  curl /api/commute with hyderabad→secunderabad — verify best_departure_time
Step 17  Write static/style.css (CSS variables + AQI level classes + animations + focus)
Step 18  Write static/app.js (callAPI + render functions + LEVEL_CONFIG + demos + copy)
Step 19  Write templates/index.html (3-tab structure + ARIA + Google Fonts)
Step 20  Load http://localhost:8000 — verify all 3 tabs render, fonts load
Step 21  Click Citizen demo → verify AQI gauge colors correctly
Step 22  Click School demo → verify POSTPONE/SAFE banner + parent alert textarea filled
Step 23  Click Commute demo → verify Google Maps iframe appears
Step 24  Tab through entire UI with keyboard → all interactive elements focusable
Step 25  Write README.md with all 4 curl test commands
Step 26  Run through RULE 18 checklist — do not skip
```

---

## RULE 18 — Pre-Demo Verification Checklist

**Backend:**
- [ ] `python main.py` zero errors
- [ ] `/health` → `{"status": "ok", "model": "gemini-2.0-flash-exp"}`
- [ ] `/api/citizen` response has: `aqi.aqi`, `aqi.level`, `advice.alert_level`, `advice.immediate_advice`
- [ ] `/api/school` response has: `recommendation.recommendation`, `recommendation.parent_alert_message`
- [ ] `/api/commute` response has: `plan.best_departure_time`, `plan.route_risk`
- [ ] Invalid city → 404 with friendly detail string (not Python error)
- [ ] `AQICN_API_KEY` not visible in network tab of browser DevTools

**Frontend:**
- [ ] Google Fonts loaded (body not using system default)
- [ ] All 3 tabs render without console errors
- [ ] Tab keyboard navigation works (arrow keys)
- [ ] Citizen demo: AQI gauge shows correct color matching `aqi.level`
- [ ] School demo: verdict banner appears (green/orange/red)
- [ ] School demo: parent alert textarea is non-empty
- [ ] School demo: Copy Alert button copies text and shows "✅ Copied!"
- [ ] Commute demo: Google Maps iframe appears in results
- [ ] Loading messages cycle every 1.8s
- [ ] Result cards animate in with stagger
- [ ] AQI level shown as color + emoji + text (never color alone)
- [ ] `aria-live="polite"` on all result regions
- [ ] `role="status"` on all loading indicators
- [ ] Error banner appears for invalid city (not raw JSON)

**Demo readiness:**
- [ ] Citizen demo end-to-end in under 10 seconds
- [ ] School demo generates parent message in under 12 seconds
- [ ] All result text ≥ 16px (readable from 2 metres)
- [ ] No placeholder text visible anywhere during demo

---

*INSTRUCTIONS.md v4.0 — AirSense — PromptWars Hyderabad, March 20, 2026*
*WAQI URL: https://api.waqi.info/feed/{city}/?token={AQICN_API_KEY}*
*Env vars: GEMINI_API_KEY | AQICN_API_KEY | GEMINI_MODEL | APP_PORT*
