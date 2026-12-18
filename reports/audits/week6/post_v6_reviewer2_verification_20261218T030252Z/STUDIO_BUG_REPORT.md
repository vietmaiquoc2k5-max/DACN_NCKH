# Ground Truth Studio incident review

| Symptom | Severity | Evidence |
| --- | --- | --- |
| Mark End captures stale timestamp | High | \`ground_truth_studio/player/index.html:14-22\` updates \`currentTime\` in the direct seek handler. Mark End uses cached \`presentationTime\` before the next video-frame callback. \`ground_truth_studio/app.py:275-282\` then maps the emitted timestamp back to a frame. |
| UI stall | Medium, occurrence unverified | \`ground_truth_studio/video_service.py:72,122-148,155-171\` can involve bounded ffprobe, synchronous frame access and bounded browser media preparation. Background work is also used. There is no browser trace, timing log or recorded UI exception for the reported incident. |
| Missing data after Save Draft | High if reproduced | 14/14 current B heads match the owner-attributed latest revision audit hash. Older blank heads can remain in SQLite after explicit round B. Pending marks block saving until the event is added or marks cleared (\`app.py:303-313,372-389\`). \`review_repository.py:231-241\` records the write and its hash with a revision guard. No prior unsaved payload or browser trace exists in this evidence. |

The committed player JavaScript executed in Node with a controlled fake video and frame callback. Cached painted frame 8 s, direct seek to 42 s, immediate Mark End emitted 8 s, next painted frame at 42 s, then Mark End emitted 42 s. Exit 0. This reproduced the stale-state path with a deterministic event order. Native browser reproduction and incident attribution remain open.

Recorded intervals were checked against native frame presentation order and timebase. A valid PTS can still point to the wrong frame for reviewer intent. Estimated provenance remains labeled, and any PTS mismatch is a hold. Use the source frame viewer to confirm intended marks, inspect the event list after Add Event, and verify the revision after a reload. Send only a redacted screen recording and user-action times if the stall or missing-save symptom recurs.
