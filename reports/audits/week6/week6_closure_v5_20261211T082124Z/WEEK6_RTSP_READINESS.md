# RTSP readiness · V5

**TESTED, loopback source. Physical four-camera soak BLOCKED.** MediaMTX 1.21.4 listened on loopback with four FFmpeg publishers republishing an existing MP4. All four CameraManager workers decoded and inferred over RTSP for 15 seconds. Decoded rates were 29.60–29.80 FPS and inference rates were 2.73–2.80 FPS. Final cumulative drop counters were 674, 678, 476 and 470. The receipt records duration, per-stream counters, latencies, reconnect counters, media/server/config/M0 hashes and exit. Notifications were disabled for the isolated integration. [Raw RTSP report and server logs](raw/rtsp)

The source audit traced per-camera worker-owned trackers and state, OpenCV/FFmpeg connection handling, reconnect scheduling, bounded inference admission, worker stop/release, masked source references and Dashboard consumption of worker snapshots. The integration exercised successful connection and processing. Physical reconnect and timeout scenarios, separate camera scenes, production database/notification delivery and the two-hour run require four authorized physical sources and a maintenance window.

