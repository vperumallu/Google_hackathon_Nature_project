"""main.py — FastAPI application entry point for AirSense."""
import asyncio
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from models import CitizenRequest, SchoolRequest, CommuteRequest
from aqi_service import get_city_aqi
from forecast_service import get_24h_forecast
from gemini_service import get_citizen_advice, get_school_recommendation, get_commute_plan

load_dotenv()

app = FastAPI(title="AirSense", description="Hyper-Local AQI Intelligence Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/")
async def index(request: Request):
    """Serve the AirSense single-page app."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    """Service liveness check."""
    return JSONResponse({
        "status": "ok",
        "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    })


@app.post("/api/citizen")
async def citizen_endpoint(req: CitizenRequest):
    """Personalised AQI health advice for a citizen."""
    print(f"--> [CITIZEN] Received request for city: {req.city}, persona: {req.persona}")
    try:
        loop = asyncio.get_event_loop()

        # Step 1: AQI
        print(f"--> [CITIZEN] Fetching AQI for {req.city}...")
        aqi = await loop.run_in_executor(None, get_city_aqi, req.city)
        if not aqi:
            print(f"ERR [CITIZEN] No AQI for {req.city}")
            raise HTTPException(
                status_code=404,
                detail=f"No AQI data for '{req.city}'. Try: hyderabad, delhi, mumbai, bangalore"
            )
        print(f"--> [CITIZEN] AQI success: {aqi.get('aqi')} at {aqi.get('station')}")

        lat = aqi.get("lat") or 17.385
        lon = aqi.get("lon") or 78.486

        # Step 2: Forecast
        print(f"--> [CITIZEN] Fetching forecast for {lat}, {lon}...")
        forecast = await loop.run_in_executor(None, get_24h_forecast, lat, lon)
        print(f"--> [CITIZEN] Forecast success: {len(forecast.get('hourly_summary', []))} steps")

        # Step 3: Gemini
        print(f"--> [CITIZEN] Requesting Gemini advice...")
        advice = await get_citizen_advice(aqi, forecast, req.persona)
        if not advice:
            print(f"ERR [CITIZEN] Gemini returned None")
            raise HTTPException(
                status_code=503,
                detail="AI analysis temporarily unavailable. Please try again in a moment."
            )
        print(f"--> [CITIZEN] Gemini success: {advice.get('health_risk')[:50]}...")

        return JSONResponse({"aqi": aqi, "forecast": forecast, "advice": advice})
    except HTTPException:
        raise
    except Exception as e:
        print(f"!! [CITIZEN] UNHANDLED ERROR: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/school")
async def school_endpoint(req: SchoolRequest):
    """School outdoor activity safety assessment + parent alert generator."""
    loop = asyncio.get_event_loop()

    # Sync WAQI call → run in thread pool
    aqi = await loop.run_in_executor(None, get_city_aqi, req.city)
    if not aqi:
        raise HTTPException(
            status_code=404,
            detail=f"No AQI data for '{req.city}'. Try: hyderabad, delhi, mumbai, bangalore"
        )

    lat = aqi.get("lat") or 17.385
    lon = aqi.get("lon") or 78.486

    # Sync OpenMeteo call → run in thread pool
    forecast = await loop.run_in_executor(None, get_24h_forecast, lat, lon)

    # Pass full school request dict to Gemini
    school_req_dict = {
        "school_name":  req.school_name,
        "city":         req.city,
        "activity":     req.activity,
        "planned_time": req.planned_time,
        "grade":        req.grade,
    }

    # Async Gemini call → await directly
    recommendation = await get_school_recommendation(aqi, forecast, school_req_dict)
    if not recommendation:
        raise HTTPException(
            status_code=503,
            detail="AI analysis temporarily unavailable. Please try again in a moment."
        )

    return JSONResponse({"aqi": aqi, "forecast": forecast, "recommendation": recommendation})


@app.post("/api/commute")
async def commute_endpoint(req: CommuteRequest):
    """Low-pollution commute plan between two cities."""
    loop = asyncio.get_event_loop()

    # Fetch both city AQIs in PARALLEL
    origin_aqi, dest_aqi = await asyncio.gather(
        loop.run_in_executor(None, get_city_aqi, req.origin_city),
        loop.run_in_executor(None, get_city_aqi, req.destination_city),
    )

    if not origin_aqi:
        raise HTTPException(
            status_code=404,
            detail=f"No AQI data for origin '{req.origin_city}'. Try: hyderabad, delhi, mumbai"
        )
    if not dest_aqi:
        raise HTTPException(
            status_code=404,
            detail=f"No AQI data for destination '{req.destination_city}'. Try: hyderabad, delhi, mumbai"
        )

    # Use origin city coordinates for forecast
    lat = origin_aqi.get("lat") or 17.385
    lon = origin_aqi.get("lon") or 78.486

    # Sync OpenMeteo call → run in thread pool
    forecast = await loop.run_in_executor(None, get_24h_forecast, lat, lon)

    req_dict = {
        "origin_city":      req.origin_city,
        "destination_city": req.destination_city,
        "departure_time":   req.departure_time,
        "transport_mode":   req.transport_mode,
        "duration_minutes": req.duration_minutes,
    }

    # Async Gemini call → await directly
    plan = await get_commute_plan(origin_aqi, dest_aqi, forecast, req_dict)
    if not plan:
        raise HTTPException(
            status_code=503,
            detail="AI analysis temporarily unavailable. Please try again in a moment."
        )

    return JSONResponse({
        "origin_aqi":  origin_aqi,
        "dest_aqi":    dest_aqi,
        "forecast":    forecast,
        "plan":        plan,
    })


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("APP_PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
