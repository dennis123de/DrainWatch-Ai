# Vision scoring (AI-01)

## Gemini setup

Copy `.env.example` to the repository-root `.env` if it does not exist. Keep the
key local: obtain it at https://aistudio.google.com/apikey and configure:

```dotenv
VISION_PROVIDER=gemini
VISION_API_KEY=your-local-key
VISION_MODEL=gemini-3.5-flash-lite
DEMO_MODE=live
```

Restart the backend after configuration changes. `.env` is ignored by Git.
The model is configurable; availability depends on the API project. The default
uses the low-latency model documented by Google:
https://aistudio.google.com/docs/models/gemini-3.5-flash-lite
REST contract: https://ai.google.dev/api/generate-content

The provider sends only resized JPEG pixels to Gemini, without EXIF/GPS. GPS
remains in the reporting workflow. Live scoring transmits image content to Google.

## Rubric and response

| Level | Severity | Visible condition |
| --- | --- | --- |
| none | 0 | No visible blockage |
| low | >0 and <34 | Minor obstruction |
| moderate | >=34 and <67 | Substantial partial obstruction |
| severe | >=67 and <=100 | Mostly or completely blocked |

`blockage_type`: plastic, sediment, vegetation, mixed, none. Zero severity uses
none. The model returns `severity`, `level`, `blockage_type`, `confidence` (0..1),
`reason`, and `needs_review`. Pydantic rejects extra fields, invalid types,
non-finite/out-of-range scores, empty explanations and mismatched levels.
Confidence below 0.7 always triggers human review. Confidence is model-reported,
not a calibrated probability. Unassessable images are instructed to return zero
confidence and needs_review=true; a zero placeholder does not mean a clear drain.
Review-required reports are stored but do not change the matched drain's score.
The existing report response fields remain unchanged; level is in scoring metadata.

## Latency and failure behavior

Images are oriented and downscaled to at most 1024 pixels on the longest edge.
Successful assessments are cached by SHA-256 of original image bytes in a bounded,
process-local LRU (256 entries). Provider instances separate model/configuration;
restarting the process clears the cache. No image bytes are stored in the cache.
Concurrent identical first requests may both call the provider.

The default HTTPX timeout is 4 seconds per network operation, with one retry and
0.2-second backoff for transient transport/server failures and invalid output.
This is not a hard end-to-end deadline. Retried requests can exceed five seconds.
Permanent HTTP errors do not retry. Failed results are never cached or silently
converted to mock scores. Upload returns 503 without saving a report on failure.
The synchronous provider runs in a thread pool to avoid blocking the event loop.

## Offline demo and seeded photos

Set `DEMO_MODE=mock`; this overrides Gemini and requires no key or vision network
access. Packaged `demo_scores.json` contains four clearly labelled illustrative
scores matching the existing MOCK-001..004 label rows. Unknown image hashes select
a deterministic fixture; this is NOT image inference.

No actual seeded photos are currently supplied. `image_hashes` is therefore empty.
To register a private shared-drive photo with a precomputed score, create a JSON
file containing the seven VisionAssessment fields above, then run:

```powershell
.\.venv\Scripts\python.exe scripts/register_demo_photo.py C:\private\drain.jpg C:\private\score.json --id FIELD-001
```

Commit only the updated manifest containing the hash and score. Do not commit
photos, GPS or private paths. Restart the backend after changing the manifest.
An exact hash match replays the registered score; renamed files match, but edited
or recompressed files need registration again. These fixtures are not a substitute
for DATA-01's real photos and two independent human labels.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q -c backend/pyproject.toml backend/tests
.\.venv\Scripts\python.exe scripts/check_vision_live.py C:\private\photos --runs 20
```

The live check sends photos to Gemini and makes uncached calls (billable according
to the API project). It prints schema success count and median uncached latency.
It must show 20/20 valid results and median below 5 seconds before claiming live
acceptance. Transport-mocked tests establish contract/error handling, not Gemini
accuracy, latency or real-photo quality. The wider labelled evaluation is AI-02.
