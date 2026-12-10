"""Shared uploaded image validation helpers."""

import warnings
from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError


def validate_image_bytes(raw_bytes: bytes) -> None:
    """Verify uploaded bytes decode safely as a bounded image."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw_bytes)) as uploaded_image:
                uploaded_image.verify()
    except (
        EOFError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        SyntaxError,
        UnidentifiedImageError,
        ValueError,
    ) as exc:
        raise HTTPException(status_code=415, detail="Uploaded file must be a valid image") from exc


async def read_and_validate_image(upload: UploadFile, max_mb: int) -> bytes:
    """Read an uploaded image up to max_mb and verify it is a valid image."""
    max_bytes = max_mb * 1024 * 1024
    raw_bytes = await upload.read(max_bytes + 1)
    if len(raw_bytes) > max_bytes:
        raise HTTPException(status_code=413, detail="Uploaded image exceeds size limit")
    validate_image_bytes(raw_bytes)
    return raw_bytes
