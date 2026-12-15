---
name: web-app-tutorial-video
description: Plan, record, revise, and export narrated web-app walkthroughs with synchronized captions. Use for screen-recorded software training, continuing a tutorial series, or fixing pacing, click timing, and navigation visibility in recorded episodes.
---

# Web App Tutorial Video

Record the actual application performing the requested workflow. For Vertex VOS series, read [VOS tutorials](references/vos-tutorials.md). For other apps, follow the conventions in the user's existing videos.

## Plan and rehearse

- Locate the app route, previous episodes, and destination. Compare the outline with the existing videos and captions before naming the next episode. Confirm the actual controls, prerequisites, decisions, and results in the current app and its tests or documentation.
- Prepare an ordered scene list with narration, actions, expected results, and reading time. Use the existing series language and voice. Rehearse with assertions for the decisions, balances, identifiers, files, or other evidence the viewer should see.
- Use isolated training data or a disposable fixture session for writes. Use only the environment and actions the user authorized. Keep sign-in, credentials, private records, and unrelated notifications outside the recording.

## Guided pacing

- Default to a guided walkthrough for new recordings and revisions unless the user requests another pace. When refreshing a series, compare the old footage and captions with the current workflow. Include missing decisions, corrections, and evidence of success.
- Teach one action at a time. Explain its purpose, point to the control for 1–2 seconds, perform the action as it is named, then explain the visible result. Keep the cursor clear of labels and amounts. Give separate fields and confirmation clicks their own beats.
- Use slower narration. After both the narration and the UI change finish, hold the settled result for 3–5 seconds before moving on. Allow 5–8 seconds of inspection for dense tables, financial figures, and paired entries. Keep the final result visible through the last line and its pause.
- Budget each scene from the later of the narration end (including the 0.10-second lead-in) and the time the result becomes readable. Add the viewing hold to that point. For example, 7 seconds of audio, a result visible at 6 seconds, and a 4-second hold need 11.1 seconds. Extend the capture or hold a stable frame. Keep speech, typing, and cursor movement natural.

## Show what you describe

- For every spoken phrase, identify the exact control, value, document section, or result the viewer needs to see. Bring it into view **before** naming it and keep it legible throughout the explanation. Wait for loading, scrolling, and transitions to settle. Keep the cursor, tooltips, captions, and overlays clear of the evidence.
- If a click hides the subject, finish describing it before clicking. Describe the result only once it appears. For comparisons, show both values together or give each its own timed explanation. Split or retime the scene, revise the line, or record again if the subject is off-screen. Check this phrase by phrase in the final MP4 before publishing.

## Record and synchronize

- Prefer Playwright for recorded browser steps and per-action checks. Show navigation when it provides context. Highlight actions and hold long enough to read dialogs and results. Rehearse scroll destinations so both the action and its effect stay visible.
- Load `scripts/tutorial_highlight.js` using Playwright's context init script before navigation, alongside the cursor indicator. Hover each target before acting. The recording overlay adds a 3px blue outline and 12% blue tint with a 150ms fade. For a noninteractive value or row, hover it and run `await locator.evaluate(el => window.tutorialHighlight(el))` in Playwright JS. Move away or call `window.tutorialHighlight(null)` to clear. Reproduce this effect in manual recordings too.
- Speak all numbers in English, even in Taglish. Write figures as displayed. The helper reads `1250` as “one thousand two hundred fifty” and `₱1,250` as “one thousand two hundred fifty pesos”. Check dates, IDs, leading zeros, and decimal precision. Use ISO dates or write the English reading for ambiguous dates and map it back to the displayed label.
- Highlight only the current word in yellow (#FFD700), with other words white. Keep each figure highlighted for its entire English reading. During pauses within a caption all words are white. Verify pronunciation and timing by listening and inspecting the rendered video.
- Generate or measure the narration before timed capture. Each scene needs time for its audio, the narration lead-in, and a viewing hold. Log scene starts in seconds against the actual video clock. In a manual capture, log the same timing marks.
- Use app-generated PDFs or documents. If a popup is absent from the main video, show its rendered page in a labeled preview. Verify print and export content against the same on-screen scope.

## Media helper

Use Python and FFmpeg/FFprobe on PATH. FFmpeg needs H.264 and AAC encoders and the libass `ass` filter. For synthesis install `python -m pip install "edge-tts>=7.2.0" num2words`. Only send training-safe text to the speech service.

Generated manifests include a `words` file per scene. Supplied narration can add `"words":"intro.words.json"` containing ordered display tokens like `[{"text":"₱1,250","start":0.2,"end":2.8}]` in seconds from the start of that audio. Use actual speech boundaries. Group the entire spoken number into one display token. With timings present, these tokens generate both the highlighted MP4 and plain two-line SRT cues. Legacy scenes without timings render with a static-caption warning. Obtain timings or regenerate narration before publishing.

1. Save ordered narration as `[{"id":"intro","text":"..."}]` and run `python scripts/tutorial_media.py narrate narration.json --work-dir scratch/voice --voice VOICE`. The default is `-15%`. Override with `--rate=-5%` or another requested rate. Scene IDs use ASCII letters, digits, hyphens, or underscores. Narration writes audio, SRT, word timings, and a manifest. For supplied narration use `[{"id":"intro","audio":"intro.wav","captions":"intro.srt","words":"intro.words.json"}]`, resolving files relative to the manifest.
2. Record the scene starts in JSON like `{"video":"capture.webm","timings":[{"id":"intro","start":2.0}],"end":13.1}`. The video path is relative to the capture JSON or absolute. The renderer allows a 0.10-second narration lead-in after each start.
3. Run `python scripts/tutorial_media.py render capture.json scratch/voice/manifest.json --output scratch/episode.mp4`. Optionally pass `--caption-map corrections.json` for a JSON object mapping spoken phrases to display labels or amounts. Output is a 1080p MP4 with captions below the application and a matching SRT.
4. Run `python scripts/tutorial_media.py verify scratch/episode.mp4` to validate the media and SRT. Review playback at normal speed. Check that captions match each action, controls stay visible, and viewers have time to read results before the next step. Confirm the holds against scene timings and measured audio durations. The renderer uses the supplied timing windows and does not add viewing pauses automatically.

## Publish or revise

Stage exports outside the destination. Publish both verified files together with the requested names and series folder. Preserve an earlier version until a revised export passes review. Retime existing footage when it contains the required actions and evidence. Re-record when an action, result, or navigation is missing. Report the file links, duration, and any meaningful differences from the request.

