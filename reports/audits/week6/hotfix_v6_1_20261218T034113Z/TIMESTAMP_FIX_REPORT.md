# Timestamp fix

A seek invalidates the previous frame generation. Buttons remain disabled while seeking, loading or awaiting a presented frame. The browser reports frame mediaTime only from a presentation callback. The server binds accepted events to the current review/source player bridge, seek revision and monotonic iframe event sequence. Server-side seek commands are separate from the selected display frame, so a mark does not echo back as an extra seek.

The backend matches the frame clock to indexed source PTS at the existing ffprobe microsecond precision. The committed annotation uses the source ordinal and its original elapsed PTS. A missing index, estimated timeline or unbound callback does not produce a browser mark. The source-frame controls remain available, including explicit estimated provenance where applicable.

T01?T05 use actual Edge seek/mark, fast forward/backward seeks, pause/resume and source switch. The Python bridge test separately rejects reordered callback sequence and mismatched seek or source bindings. T16 exercises native Edge VFR plus unit coverage of CFR and VFR source PTS. The integrated CFR fixture reads the accepted onset/offset and verifies the saved event list.
