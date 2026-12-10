# DEMO-05: Backup video recording plan

**Recording status:** Not recorded. This plan prepares the three-minute capture;
it is not evidence that a video has been made or stored.

## Recording setup

- Capture the current demo build in landscape 16:9 at 1920×1080 when possible.
- Use a staging or local instance with seeded data. Avoid recording against a
  public judging deployment if the report flow writes test data.
- Use an approved drain photo with no faces, number plates, or private property.
- Close notifications and unrelated windows; check the recording for secrets,
  personal information, and accidental pauses before keeping it.
- Record while online so the map basemap can load. The app can fall back to
  bundled demo data when its API is unavailable, but the OpenStreetMap tiles
  still require a network connection. The video file is the offline fallback.

## Three-minute capture script

| Time | Screen action | Narration |
| --- | --- | --- |
| 0:00–0:20 | Show the DrainWatch AI title/brand mark, then the map. | “DrainWatch AI helps city teams decide which blocked drains to clear first, using a photo report, estimated exposure, and rainfall context.” |
| 0:20–0:50 | Open `/report`, select the approved sample photo, submit, and pause on the result. | “A field worker submits a drain photo and location. The demo estimates blockage severity and type; uncertain or sample results still need field review.” |
| 0:50–1:20 | Open the map and select the reported or highest-ranked drain. | “The map ranks drains by a relative risk index. The score combines severity, estimated exposure, and rainfall; it is not a flood-depth prediction.” |
| 1:20–1:55 | Open `/plan`, set 3 crews and 8 hours, generate the plan, and show one route. | “A team can choose its crew count and shift length to get an ordered cleanup plan. Homes protected and risk reduction are estimates.” |
| 1:55–2:25 | Open `/simulate`, move the rainfall slider, and toggle cleanup on and off. | “The simulator compares estimated zone risk under different rainfall and cleanup assumptions.” |
| 2:25–2:45 | Show a simple validation/limits slide or the limitations page. | “The historical backtest is still pending. Our terrain data is coarse, the study area is provisional, and the index is heuristic.” |
| 2:45–3:00 | Return to the brand/title or map view. | “DrainWatch supports prioritisation. The next step is field validation with local teams.” |

**Target duration:** 2:50–3:00. Trim pauses and repeated clicks; do not remove
the explanation that scores and impact figures are estimates.

## Save and verify the offline copies

1. Export a standard MP4 and note its filename, duration, and size.
2. Save one copy on the presentation laptop and a second copy in the team’s
   shared drive or on a separate USB/device. Do not commit the video to Git.
3. Turn off Wi-Fi and play the local copy from beginning to end. Confirm picture
   and audio work without buffering.
4. Open the second copy on its target device or from the USB while offline and
   confirm it plays.
5. Record the two storage locations and verification date below.

| Check | Result / details |
| --- | --- |
| Video file recorded | Not recorded |
| Duration ≤ 3 minutes | Not checked |
| Primary offline copy |  |
| Backup copy |  |
| Playback verified with Wi-Fi off | Not checked |
| Playback verified from backup location | Not checked |
| Verified by / date |  |
