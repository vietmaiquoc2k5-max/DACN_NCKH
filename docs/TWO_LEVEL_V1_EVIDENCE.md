# Two-level alert V1: experimental foundation evidence

Status: **not integrated, not accepted for operation**. The existing application
still sounds its siren and queues Telegram immediately after AI confirmation.
The experimental store does not change that behavior. Do not interpret these
tests as evidence that the requested two-level workflow is operational.

The 10-second delay is an experimental user policy, not a certified fire-safety
standard. It applies only to the supplementary FireWatch channel and must not
interfere with the building fire alarm. Live automatic mode requires explicit
administrator approval; V1 uses laptop speakers only.

| Acceptance item | Status / evidence |
|---|---|
| Independent persisted 10-second deadlines | Prototype store; test passes |
| Atomic human/automatic decision, false-alarm reason and audit | Prototype store; tests pass; caller authorization still required |
| Deadline survives process restart | Persisted deadline tested; background recovery worker missing |
| Backend scheduler and reliable escalation delivery | Missing |
| Operator dashboard, distinct sound and controls | Missing |
| Integrate verified detections and suppress early siren/Telegram | Missing; existing behavior remains active |
| Multiple-floor emergency aggregation and voice update | Missing |
| Exact approved offline My Duyen voice assets and floor plans | Missing; existing assets need review and regeneration |
| Live-camera admin approval, end-to-end authorization and audit | Missing |
| Scientific Gate and full regression | Not run |
| Drill and live hardware acceptance | Not run |

Test evidence: `.venv/Scripts/python.exe -m pytest tests/test_two_level_store.py -q`
on 2026-12-22: 4 passed. Cases cover independent deadlines, acknowledgement,
false alarm isolation, expiry at the deadline after reopening SQLite, and a
concurrent human-decision race. These are unit tests, not operational evidence.

Exploratory local benchmark: 100 sequential incident inserts in 0.345 s, using
the existing local Python environment and a temporary SQLite database. This is
not an inference, end-to-end latency, durability, load, or acceptance benchmark.
No GitHub commit, external delivery, or hardware test was performed.

Before integration, define crash-safe delivery semantics for each output,
authorization at the service boundary, clock adjustment handling, liveness and
failure indication, incident identity and retention, and recovery behavior.
Prove that all old immediate paths and independent follow-up paths are covered;
validate the complete system and Scientific Gate in drill mode before any live
approval. SQLite transitions alone do not guarantee exactly-once physical audio
or Telegram delivery after an ambiguous interruption.
