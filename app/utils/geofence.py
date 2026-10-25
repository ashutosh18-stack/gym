import math

# Default MuscleVault Gym Coordinates (New Delhi / Configurable)
DEFAULT_GYM_LAT = 28.6139
DEFAULT_GYM_LON = 77.2090
DEFAULT_MAX_DISTANCE_METERS = 50.0  # Strict 50-meter perimeter

def haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on the Earth
    specified in decimal degrees (latitude, longitude) using the Haversine formula.
    Returns distance in meters.
    """
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None

    # Earth radius in meters
    R = 6371000.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0)**2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0)**2

    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def is_within_geofence(user_lat: float, user_lon: float,
                       center_lat: float, center_lon: float,
                       max_meters: float = DEFAULT_MAX_DISTANCE_METERS) -> tuple[bool, float]:
    """
    Checks if (user_lat, user_lon) is within max_meters of (center_lat, center_lon).
    Returns (is_within: bool, distance_meters: float).
    """
    if user_lat is None or user_lon is None:
        return False, None
    if center_lat is None or center_lon is None:
        center_lat, center_lon = DEFAULT_GYM_LAT, DEFAULT_GYM_LON

    dist = haversine_distance_meters(user_lat, user_lon, center_lat, center_lon)
    return (dist <= max_meters), dist
