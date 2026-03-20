"""gemini_service.py — Gemini 1.5 Flash AI advice for all 3 AirSense features."""
import os
import json
import re
from dotenv import load_dotenv
from google import genai
from google.genai import types
from prompt_builder import (
    build_citizen_prompt,
    build_school_prompt,
    build_commute_prompt,
)

load_dotenv(override=True)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def _parse(response) -> dict | None:
    """
    Safely parse JSON from Gemini response. 
    Handles markdown fences, leading/trailing junk, and partial content.
    """
    try:
        raw = response.text.strip()
        # Find the first occurrences of { and last } to extract JSON
        match = re.search(r'(\{.*\})', raw, re.DOTALL)
        if match:
            json_str = match.group(1)
        else:
            json_str = raw

        # Strip markdown fences if present
        if "```json" in json_str:
            json_str = json_str.split("```json")[1].split("```")[0].strip()
        elif "```" in json_str:
            json_str = json_str.split("```")[1].split("```")[0].strip()

        return json.loads(json_str)
    except (json.JSONDecodeError, AttributeError, Exception) as e:
        print(f"[GeminiService] JSON parse error: {e}")
        print(f"[GeminiService] RAW CONTENT: {repr(raw)[:1000]}")
        return None


async def get_citizen_advice(
    aqi: dict, forecast: dict, persona: str
) -> dict | None:
    """Generate personalised health advice for a citizen based on live AQI."""
    try:
        prompt = build_citizen_prompt(aqi, forecast, persona)
        response = await client.aio.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=1500,
            )
        )
        return _parse(response)
    except Exception as e:
        print(f"[GeminiService] Citizen advice error: {e}")
        return None


async def get_school_recommendation(
    aqi: dict, forecast: dict, school_req: dict
) -> dict | None:
    """Generate school outdoor activity safety recommendation."""
    try:
        prompt = build_school_prompt(aqi, forecast, school_req)
        response = await client.aio.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=1500,
            )
        )
        return _parse(response)
    except Exception as e:
        print(f"[GeminiService] School recommendation error: {e}")
        return None


async def get_commute_plan(
    origin_aqi: dict, dest_aqi: dict, forecast: dict, req: dict
) -> dict | None:
    """Generate low-pollution commute plan between two cities."""
    try:
        prompt = build_commute_prompt(origin_aqi, dest_aqi, forecast, req)
        response = await client.aio.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=1500,
            )
        )
        return _parse(response)
    except Exception as e:
        print(f"[GeminiService] Commute plan error: {e}")
        return None
