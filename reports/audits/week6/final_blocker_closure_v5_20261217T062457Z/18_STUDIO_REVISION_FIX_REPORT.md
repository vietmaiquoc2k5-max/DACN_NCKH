# Studio revision, progress and performance

## Revision and submission

V4 derived the form identity from the latest head read on every rerun. When a second tab saved between display and submit, Streamlit could render a differently keyed form before consuming the older action. The SQLite `BEGIN IMMEDIATE` transaction, ownership checks and optimistic revision check already protected persisted history.

V5 binds the editor to the revision read when the reviewer opens evidence. A newer saved revision disables editing until the reviewer chooses **Reload saved revision**. That action reloads persisted values and discards the tab's unsaved form values. If a concurrent save wins after the page has read the head, the transactional guard rejects the stale write and the page refreshes to show the same conflict or the submitted lock. A successful write advances the editor revision and shows the resulting revision number. The schema, previous rows and submitted-lock policy are preserved.

The page shows pending, draft, submitted, PTS HOLD and available counts separately. **Next eligible candidate** skips submitted and HOLD cases within the active filters. Eligibility here means a case can enter the review workflow. A successful submit still requires decision, evidence and independent-context validation. Drafts can be saved while on PTS HOLD. The page continues to show single-account submitted reviews as awaiting independent verification.

## Performance

A page render now makes one live reviewer snapshot read instead of two. Export generation takes place when requested and reauthorizes the account at execution. The metadata cache rechecks all pinned input bytes each time and only reuses parsing results for an identical verified manifest, split ledger, HOLD ledger and checkpoint policy. Cached metadata contains no private reviewer records. Video and still checks remain fresh on evidence open and before each save or submit.

On an isolated AppTest fixture, median filter rerun time was 31.12 ms on V4 and 24.76 ms on V5. An interleaved repeat on the final parser measured median metadata loading of 6.79 ms and 4.79 ms respectively. Opening the archived 952 MB example in AppTest took 1.42 s on V4 and 1.49 s on V5. The source hash remains the dominant cost. Initial AppTest render and allocation peak are recorded as descriptive observations. Direct browser playback, whole-server cold startup and native resident memory were outside this measurement. See [measurement samples](19_STUDIO_PERFORMANCE_BEFORE_AFTER.json).

The isolated tests exercise stale editor reload, optimistic conflict, successful revision refresh, immutability after submission, account isolation, HOLD enforcement, eligible navigation, and same-size, same-timestamp metadata invalidation.
