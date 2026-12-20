# Week 6 dataset and checkpoint provenance

| Artifact | Recorded pin or scope | Acceptance |
| --- | --- | --- |
| D-Fire Clean V1 | 12,983 images and 19,589 boxes in the strict internal preview. The loader receipt records 9,037 Train, 1,793 Validation and 2,153 Test images. | Internal preview. Test PA1 and quarantine remain in force. Rights and physical-source evidence remain pending for 257 historical Train/Validation groups covering 752 rows. |
| Vietnam dataset | Use the repository split manifest and exact source bindings. Held-out video exposure is subject to separate canonical, review, rights and isolation checks. | No membership change. The reviewed technical candidates do not yet supply admissible exposure. |
| M0 | Run `yolov8n_seed42`. Checkpoint SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. | Historical checkpoint bytes. Training source commit and permitted dataset binding still require authority. |
| Strategy C | Run `run_replay_20_percent_seed42`. Checkpoint SHA-256 `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df`. Historical mixed epoch recorded 147 D-Fire presentations out of 732. | Historical run receipt. The replay measurement does not establish a clean production lineage. |
| B2 MobileNetV3 | The guarded Train/Validation preflight exists. | No qualifying checkpoint or production training run is established. No substitute classification result is used as detection evidence. |

The [V12.6 checkpoint lineage record](../../reports/audits/week6/v12_6_final_execution/CHECKPOINT_LINEAGE_FINAL.json) and [strict loader receipt](../../reports/audits/week6/v11_2_blocker_closure/raw/DFIRE_LOADER_PREFLIGHT_V12.json) retain the supporting pins and run metadata. Keep raw media, private rights records, and model binaries outside this Git handoff.
