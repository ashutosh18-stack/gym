"""
attendance.py — Attendance session helper utilities for MuscleVault GymRetain AI.
Handles automatic time-slot session period detection (Morning, Afternoon, Evening)
and daily session lifecycle management.
"""
from datetime import datetime, date
from app.extensions import db
from app.models import AttendanceSession


def get_current_session_period(dt=None):
    """
    Automatically determine the workout session period based on time of day.
    - Morning: 05:00 AM to 11:59 AM
    - Afternoon: 12:00 PM to 04:59 PM
    - Evening: 05:00 PM to 04:59 AM
    """
    if dt is None:
        dt = datetime.now()
    hour = dt.hour
    if 5 <= hour < 12:
        return "Morning"
    elif 12 <= hour < 17:
        return "Afternoon"
    else:
        return "Evening"


def get_session_badge_meta(period):
    """Return styling metadata for a given session period."""
    period_lower = (period or "").lower()
    if period_lower == 'morning':
        return {
            'name': 'Morning Session',
            'period': 'Morning',
            'icon': 'fa-solid fa-sun',
            'color': '#F59E0B',
            'bg': 'rgba(245, 158, 11, 0.14)',
            'border': 'rgba(245, 158, 11, 0.35)',
            'time_range': '05:00 AM - 12:00 PM'
        }
    elif period_lower == 'afternoon':
        return {
            'name': 'Afternoon Session',
            'period': 'Afternoon',
            'icon': 'fa-solid fa-cloud-sun',
            'color': '#3B82F6',
            'bg': 'rgba(59, 130, 246, 0.14)',
            'border': 'rgba(59, 130, 246, 0.35)',
            'time_range': '12:00 PM - 05:00 PM'
        }
    else:
        return {
            'name': 'Evening Session',
            'period': 'Evening',
            'icon': 'fa-solid fa-moon',
            'color': '#A855F7',
            'bg': 'rgba(168, 85, 247, 0.14)',
            'border': 'rgba(168, 85, 247, 0.35)',
            'time_range': '05:00 PM - 11:00 PM'
        }


def get_today_active_session():
    """
    Fetch the currently active attendance session for today.
    If an active session from a previous day is still marked active, automatically ends it.
    """
    today = date.today()
    session = AttendanceSession.query.filter_by(is_active=True).first()
    if session:
        if session.session_date != today:
            # Auto-expire yesterday's lingering session
            session.is_active = False
            session.ended_at = datetime.utcnow()
            db.session.commit()
            return None
        return session
    return None
