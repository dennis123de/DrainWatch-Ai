"""Haversine distance, EXIF GPS extraction, and nearest-drain matching."""

import math
import struct
from io import BytesIO

import piexif
from PIL import Image


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points in kilometres."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(min(1.0, max(0.0, a))))


def _dms_to_deg(dms: tuple, ref: bytes | str) -> float:
    deg = dms[0][0] / dms[0][1]
    minute = dms[1][0] / dms[1][1]
    sec = dms[2][0] / dms[2][1]
    if not (deg >= 0 and 0 <= minute < 60 and 0 <= sec < 60):
        raise ValueError("Invalid EXIF angle")
    val = deg + minute / 60.0 + sec / 3600.0
    ref_str = ref.decode() if isinstance(ref, bytes) else ref
    if ref_str in ("S", "W"):
        val = -val
    return val


def valid_coordinates(lat: float, lon: float) -> bool:
    return math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180


def resolve_coordinates(lat, lon, exif_lat, exif_lon) -> tuple[float, float]:
    """Use a complete manual pair, or a complete EXIF pair; never mix sources."""
    if (lat is None) != (lon is None):
        raise ValueError("Provide both lat and lon together")
    if lat is None:
        lat, lon = exif_lat, exif_lon
    if lat is None or lon is None:
        raise ValueError("Location (lat/lon or EXIF GPS) is required")
    if not valid_coordinates(lat, lon):
        raise ValueError("Latitude must be -90..90 and longitude -180..180, both finite")
    return lat, lon


def extract_exif_gps(image_bytes: bytes) -> tuple[float | None, float | None]:
    """Extract (lat, lon) from image EXIF metadata if present, else (None, None)."""
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            exif_bytes = img.info.get("exif")
        if not exif_bytes:
            return None, None
        gps = piexif.load(exif_bytes).get("GPS", {})
        if not gps:
            return None, None
        if gps.get(piexif.GPSIFD.GPSLatitudeRef) not in (b"N", b"S", "N", "S"):
            return None, None
        if gps.get(piexif.GPSIFD.GPSLongitudeRef) not in (b"E", b"W", "E", "W"):
            return None, None
        lat = _dms_to_deg(gps[piexif.GPSIFD.GPSLatitude], gps[piexif.GPSIFD.GPSLatitudeRef])
        lon = _dms_to_deg(gps[piexif.GPSIFD.GPSLongitude], gps[piexif.GPSIFD.GPSLongitudeRef])
        return (lat, lon) if valid_coordinates(lat, lon) else (None, None)
    except (
        KeyError,
        ValueError,
        TypeError,
        ZeroDivisionError,
        OSError,
        IndexError,
        OverflowError,
        struct.error,
    ):
        return None, None
