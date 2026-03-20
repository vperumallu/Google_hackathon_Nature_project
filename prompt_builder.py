"""prompt_builder.py — Gemini prompt constructors for all 3 AirSense features."""


def build_citizen_prompt(aqi: dict, forecast: dict, persona: str) -> str:
    """
    Build a Gemini prompt for personalised citizen AQI health advice.
    Injects real sensor numbers — no vague summaries.
    """
    hourly_preview = forecast.get("hourly_summary", [])[:6]

    persona_context = {
        "child":   "Children (5-12 yrs) are highly vulnerable — lungs still developing, breathe more air per kg of body weight.",
        "elderly": "Elderly adults (65+) have reduced lung/heart capacity, higher risk of PM2.5 triggering cardiac events.",
        "asthma":  "Person with asthma — even moderate AQI can trigger bronchospasm; carry rescue inhaler.",
        "athlete": "Active athlete exercising outdoors breathes 10-20x more air — exposure multiplies significantly.",
        "adult":   "Healthy adult — standard precautions apply, sensitive if exercising vigorously outdoors.",
    }.get(persona, "Adult — standard precautions apply.")

    prompt = f"""You are AirSense, an AI air quality advisor. Analyze the following real-time AQI data and provide 
personalised health guidance for this specific person.

=== LIVE AQI DATA ===
Current AQI: {aqi['aqi']} ({aqi['level'].replace('_', ' ').title()})
City: {aqi.get('city', 'Unknown')}
Dominant pollutant: {aqi.get('dominant', 'pm25')}
PM2.5: {aqi.get('pm25', 'N/A')} μg/m³
PM10:  {aqi.get('pm10', 'N/A')} μg/m³
NO2:   {aqi.get('no2', 'N/A')} μg/m³
O3:    {aqi.get('o3', 'N/A')} μg/m³
Last updated: {aqi.get('updated_at', 'N/A')}

=== 24-HOUR FORECAST ===
Best outdoor window today: {forecast.get('best_outdoor_window', 'N/A')} (PM2.5 = {forecast.get('best_window_pm25', 'N/A')} μg/m³)
Next 12 hours: {hourly_preview}

=== PERSONA ===
User type: {persona}
Health context: {persona_context}

Based on this data, provide specific, actionable advice. Use the real numbers in your reasoning.

Return a JSON object matching this EXACT schema:
{{
  "alert_level": "green | yellow | orange | red | purple",
  "aqi_category": "Good | Moderate | Unhealthy for Sensitive | Unhealthy | Very Unhealthy | Hazardous",
  "health_risk": "One sentence tailored to the persona and actual AQI value",
  "immediate_advice": ["Tip 1 with specific action", "Tip 2 with specific action", "Tip 3 with specific action"],
  "best_outdoor_window": "{forecast.get('best_outdoor_window', 'N/A')}",
  "best_window_reason": "Why PM2.5 is lower at this time based on forecast data",
  "mask_required": true or false,
  "mask_type": "N95 | surgical | cloth | none",
  "indoor_tip": "Specific indoor air quality tip relevant to the current AQI level"
}}

Return ONLY valid JSON matching the schema above. No markdown. No explanation. No preamble."""
    return prompt


def build_school_prompt(aqi: dict, forecast: dict, school_req: dict) -> str:
    """
    Build a Gemini prompt for school outdoor activity safety assessment.
    Matches planned_time to nearest hourly_summary entry for PM2.5 at that hour.
    """
    school_name  = school_req.get("school_name", "School")
    activity     = school_req.get("activity", "outdoor activity").replace("_", " ")
    planned_time = school_req.get("planned_time", "10:00 AM")
    grade        = school_req.get("grade", "primary")

    # Match planned_time to nearest hourly_summary entry
    hourly = forecast.get("hourly_summary", [])
    planned_pm25 = None
    if hourly:
        try:
            from datetime import datetime
            pt = datetime.strptime(planned_time, "%I:%M %p")
            for entry in hourly:
                ht = datetime.strptime(entry["hour"], "%I %p")
                if ht.hour == pt.hour or abs(ht.hour - pt.hour) <= 1:
                    planned_pm25 = entry["pm25"]
                    break
            if planned_pm25 is None:
                planned_pm25 = hourly[0]["pm25"]
        except Exception:
            planned_pm25 = aqi.get("pm25", "N/A")

    grade_context = {
        "primary": "Primary school children (ages 5-10) are most vulnerable — lungs still developing, breathe more air per body weight, less able to recognise symptoms.",
        "middle":  "Middle school students (ages 11-13) — developing lungs, moderate vulnerability, active during outdoor play.",
        "high":    "High school students (ages 14-18) — near-adult lung capacity, lower vulnerability but still sensitive during vigorous exercise.",
    }.get(grade, "Students — follow standard precautions.")

    prompt = f"""You are AirSense School Safety Advisor. A school administrator needs an immediate outdoor activity safety decision.

=== LIVE AQI DATA ===
Current AQI: {aqi['aqi']} ({aqi['level'].replace('_', ' ').title()})
School Location (City): {aqi.get('city', school_req.get('city', 'Unknown'))}
Dominant pollutant: {aqi.get('dominant', 'pm25')}
PM2.5 right now: {aqi.get('pm25', 'N/A')} μg/m³
PM10 right now:  {aqi.get('pm10', 'N/A')} μg/m³

=== ACTIVITY DETAILS ===
School: {school_name}
Activity: {activity}
Planned time: {planned_time}
PM2.5 forecast at {planned_time}: {planned_pm25} μg/m³
Grade: {grade}
Grade context: {grade_context}

=== 24-HOUR FORECAST ===
Best outdoor window: {forecast.get('best_outdoor_window', 'N/A')} (PM2.5 = {forecast.get('best_window_pm25', 'N/A')} μg/m³)
Hourly PM2.5 forecast: {hourly}

WHO guidelines: PM2.5 >35 μg/m³ is unhealthy for children. Primary school children are especially vulnerable.
AQI >100 = sensitive groups affected. AQI >150 = unhealthy for all children outdoors.

Make a clear, immediate decision. If rescheduling is possible to the best_outdoor_window time, recommend it.
The parent_alert_message must be formal, include school name, AQI value, activity name, and the new recommended time.

Return a JSON object matching this EXACT schema:
{{
  "recommendation": "safe | postpone | cancel",
  "alert_level": "green | yellow | orange | red | purple",
  "reason": "Specific reason citing actual AQI={aqi['aqi']} and PM2.5={planned_pm25} μg/m³ at {planned_time}",
  "recommended_time": "{forecast.get('best_outdoor_window', 'N/A')}",
  "recommended_time_pm25": {forecast.get('best_window_pm25', 0)},
  "parent_alert_message": "Dear Parents, due to [reason] (AQI {aqi['aqi']}) at {school_name}, outdoor {activity} scheduled for {planned_time} has been [action] to [new time] when conditions improve. — School Administration",
  "indoor_alternative": "Specific indoor location or activity suitable as replacement",
  "protective_measures": ["Measure 1 specific to this AQI level", "Measure 2", "Measure 3"],
  "recovery_expected_by": "Time when conditions improve, based on forecast"
}}

Return ONLY valid JSON matching the schema above. No markdown. No explanation. No preamble."""
    return prompt


def build_commute_prompt(origin_aqi: dict, dest_aqi: dict, forecast: dict, req: dict) -> str:
    """
    Build a Gemini prompt for low-pollution commute planning.
    Injects both origin and destination AQI, transport mode exposure context.
    """
    origin_city    = req.get("origin_city", "origin")
    dest_city      = req.get("destination_city", "destination")
    departure_time = req.get("departure_time", "8:00 AM")
    transport_mode = req.get("transport_mode", "car")
    duration_mins  = req.get("duration_minutes", 30)

    # Transport exposure multiplier notes
    transport_context = {
        "walking":     "Walking: breathes 3× more pollution than car occupant (heavier breathing, no cabin filtration, near road level).",
        "cycling":     "Cycling: breathes 3× more pollution than car occupant (heavy breathing, no shelter, directly in traffic exhaust).",
        "two_wheeler": "Two-wheeler (motorcycle/scooter): open cabin, higher exposure than car, breathes ~2× more pollution. No HVAC filtration.",
        "car":         "Car: closed cabin provides ~30% reduction in PM2.5 vs outside. Keep windows up, use recirculate mode.",
        "metro":       "Metro/subway: filtered/enclosed environment, ~60-70% lower exposure than outdoor. Best option.",
        "bus":         "Bus: semi-enclosed; open windows increase exposure significantly. Try to use AC bus with windows closed.",
    }.get(transport_mode, "Standard commute — apply general precautions.")

    # Find hourly forecast nearest to departure_time
    hourly = forecast.get("hourly_summary", [])
    departure_pm25 = None
    if hourly:
        try:
            from datetime import datetime
            dt = datetime.strptime(departure_time, "%I:%M %p")
            for entry in hourly:
                ht = datetime.strptime(entry["hour"], "%I %p")
                if ht.hour == dt.hour or abs(ht.hour - dt.hour) <= 1:
                    departure_pm25 = entry["pm25"]
                    break
            if departure_pm25 is None:
                departure_pm25 = hourly[0]["pm25"]
        except Exception:
            departure_pm25 = origin_aqi.get("pm25", "N/A")

    prompt = f"""You are AirSense Commute Planner. A commuter needs air pollution safety guidance for their journey.

=== ORIGIN: {origin_city.title()} ===
AQI: {origin_aqi.get('aqi', 'N/A')} ({origin_aqi.get('level', '').replace('_', ' ').title()})
PM2.5: {origin_aqi.get('pm25', 'N/A')} μg/m³
PM10:  {origin_aqi.get('pm10', 'N/A')} μg/m³

=== DESTINATION: {dest_city.title()} ===
AQI: {dest_aqi.get('aqi', 'N/A')} ({dest_aqi.get('level', '').replace('_', ' ').title()})
PM2.5: {dest_aqi.get('pm25', 'N/A')} μg/m³
PM10:  {dest_aqi.get('pm10', 'N/A')} μg/m³

=== COMMUTE DETAILS ===
Departure time: {departure_time}
Transport mode: {transport_mode}
Duration: {duration_mins} minutes
PM2.5 at departure time ({departure_time}): {departure_pm25} μg/m³

=== TRANSPORT EXPOSURE CONTEXT ===
{transport_context}

=== 24-HOUR FORECAST ===
Best outdoor window: {forecast.get('best_outdoor_window', 'N/A')} (PM2.5 = {forecast.get('best_window_pm25', 'N/A')} μg/m³)
Next 8 hours: {hourly[:4]}

Based on exposure duration ({duration_mins} min), transport mode, and both city AQI values, assess commute risk.
Calculate estimated total PM2.5 exposure considering transport mode multiplier.

Return a JSON object matching this EXACT schema:
{{
  "route_risk": "low | medium | high | very_high",
  "risk_reason": "Specific reason citing PM2.5={departure_pm25} μg/m³ on {transport_mode} for {duration_mins} min",
  "best_departure_time": "Best time to depart based on PM2.5 forecast",
  "best_departure_pm25": 0.0,
  "estimated_exposure_μgm3": 0.0,
  "mask_required": true or false,
  "mask_type": "N95 | surgical | cloth | none",
  "transport_advice": "Specific advice for {transport_mode} commuter",
  "protection_tips": ["Tip 1 specific to transport mode and AQI", "Tip 2", "Tip 3"],
  "alternative_mode": "Alternative with lower exposure and why",
  "avoid_peak_hour_reason": "Why their current departure time of {departure_time} is risky (or safe)"
}}

Return ONLY valid JSON matching the schema above. No markdown. No explanation. No preamble."""
    return prompt
