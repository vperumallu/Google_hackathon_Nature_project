"""models.py — Pydantic request models for AirSense API."""
from pydantic import BaseModel
from typing import Optional


class CitizenRequest(BaseModel):
    city: str
    persona: str  # adult | child | elderly | asthma | athlete


class SchoolRequest(BaseModel):
    school_name: str
    city: str
    activity: str       # recess | sports_day | nature_walk | assembly | pe_class
    planned_time: str   # "10:30 AM"
    grade: str          # primary | middle | high


class CommuteRequest(BaseModel):
    origin_city: str
    destination_city: str
    departure_time: str   # "8:00 AM"
    transport_mode: str   # walking | cycling | two_wheeler | car | metro | bus
    duration_minutes: int = 30
