# Week 6 scientific acceptance and reproducibility

Scientific Gate remains blocked while production authorization and scientific evidence are incomplete. The V16.7 event workflow was verified on isolated SQLite, media, signed receipts and a test trust root. Production adjudicator enrollment, owner-approved event policy, production deployment, scientific scope signatures and permits are separate decisions.

| Milestone | Acceptance condition | Current gate position |
| --- | --- | --- |
| MT1 data and event truth | Five eligible positive events and at least 18,000 seconds of admissible negative exposure | Blocked. Four canonical positive source receipts and technical negative timelines are available. Production review and rights evidence are incomplete. |
| MT2 detector comparators | Qualifying checkpoints tied to dataset, split, training source and run identity | Partial. M0 and Strategy C have historical pins. B2 remains unqualified. |
| MT3 operating point and ablation | FAR reduction of at least 50%, event recall loss of at most five percentage points, and mean delay at most 10 seconds | Official run not started. FAR is undefined with zero admissible exposure. |
| MT4 domain adaptation | Review the Vietnam Validation improvement and D-Fire Validation retention against the prescribed thresholds | Historical Strategy C pilot fell short of the threshold. Keep the pilot separate from official acceptance. |
| MT5 backend throughput | Four streams with at least 5 CPU FPS or 15 GPU FPS per stream, as applicable | Historical file-input benchmark met the backend thresholds. Physical RTSP and hardware acceptance require separate evidence. |

Keep the independent Test split locked out of operating-point selection. Once the Scientific Gate and scoped permit are valid, use the checked-in Week 6 experiment protocol and record the source SHA, run ID, dataset/config/checkpoint pins, native PTS trace, eligibility windows and exit codes. Preserve diagnostic reports as such. The error catalog requires at least 50 independently verified cases, with Test candidates held for audit only.

The CI workflow separates fixture/unit tests and browser acceptance. Cite the Actions run for the exact publication SHA when comparing CI with a local full regression. The isolated browser job explicitly enables browser tests and uses the pinned Playwright dependency.
