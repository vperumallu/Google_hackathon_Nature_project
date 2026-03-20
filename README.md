# AirSense — Hyper-Local AQI Intelligence Platform

AirSense bridges unstructured human intent (city names, activity schedules, commute routes) with complex air quality systems (live WAQI sensors + OpenMeteo 24hr forecasts) to deliver life-saving, Gemini-powered advice for citizens, teachers, and commuters.

## Setup
1. Ensure `.env` has your `GEMINI_API_KEY` and `AQICN_API_KEY`.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python main.py
   ```
4. Visit [http://localhost:8000](http://localhost:8000)

## API Endpoints
- **POST /api/citizen** — Personalised AQI health advice
- **POST /api/school** — School activity safety + parent alert generator
- **POST /api/commute** — Low-pollution commute plan
- **GET /health** — Service liveness check

## Test Commands
```bash
# Citizen
curl -X POST http://localhost:8000/api/citizen \
  -H "Content-Type: application/json" \
  -d '{"city":"hyderabad","persona":"child"}'

# School
curl -X POST http://localhost:8000/api/school \
  -H "Content-Type: application/json" \
  -d '{"school_name":"DPS Hyderabad","city":"hyderabad","activity":"sports_day","planned_time":"10:30 AM","grade":"primary"}'

# Commute
curl -X POST http://localhost:8000/api/commute \
  -H "Content-Type: application/json" \
  -d '{"origin_city":"hyderabad","destination_city":"secunderabad","departure_time":"8:00 AM","transport_mode":"two_wheeler","duration_minutes":25}'
```

## Tech Stack
- Python 3.11 · FastAPI · Gemini 2.0 Flash
- Google Search Grounding · WAQI/AQICN Real-time AQI
- OpenMeteo Air Quality Forecast · Google Maps

## Built at PromptWars Hyderabad, March 2026
