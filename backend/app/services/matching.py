"""Haversine distance, EXIF GPS extraction, and nearest-drain matching."""

import math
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
    return 2 * r * math.asin(math.sqrt(a))


def _dms_to_deg(dms: tuple, ref: bytes | str) -> float:
    deg = dms[0][0] / dms[0][1]
    minute = dms[1][0] / dms[1][1]
    sec = dms[2][0] / dms[2][1]
    val = deg + minute / 60.0 + sec / 3600.0
    ref_str = ref.decode() if isinstance(ref, bytes) else ref
    if ref_str in ("S", "W"):
        val = -val
    return val


def extract_exif_gps(image_bytes: bytes) -> tuple[float | None, float | None]:
    """Extract (lat, lon) from image EXIF metadata if present, else (None, None)."""
    try:
        img = Image.open(BytesIO(image_bytes))
        exif_bytes = img.info.get("exif")
        if not exif_bytes:
            return None, None
        gps = piexif.load(exif_bytes).get("GPS", {})
        if not gps:
            return None, None
        lat = _dms_to_deg(gps[piexif.GPSIFD.GPSLatitude], gps[piexif.GPSIFD.GPSLatitudeRef])
        lon = _dms_to_deg(gps[piexif.GPSIFD.GPSLongitude], gps[piexif.GPSIFD.GPSLongitudeRef])
        return lat, lon
    except (KeyError, ValueError, TypeError, ZeroDivisionError, OSError):
        return None, None
