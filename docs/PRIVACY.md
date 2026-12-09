# Photo and Location Privacy

Only photograph the drain being reported. Do not upload images containing faces,
license plates, identity documents, or other personal information, and do not enter
personal information in report notes.

The API reads GPS coordinates from image EXIF when explicit coordinates are not
provided. It does not retain the uploaded image bytes; the current report endpoint
stores the report and location fields in SQLite, including `exif_lat` and `exif_lon`
when present. Those coordinates remain with the report until the database or report
is removed; the application does not currently enforce a retention period.

With `VISION_PROVIDER=gemini` and `DEMO_MODE=live`, resized image pixels are sent
to Google's Gemini API for assessment. The provider removes EXIF/GPS metadata
before transmission; visible content is still sent. Consult the API project's
applicable data-use and retention terms. `DEMO_MODE=mock` performs no external
vision request. See [vision setup](VISION.md) for configuration and limitations.
