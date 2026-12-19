# Commands and environments

Commands below are relative to the repository root. `<FIXTURE>` denotes a fresh, isolated scratch directory. `python` denotes the repository `.venv/Scripts/python.exe`.

| Check | Command | Exit evidence |
|---|---|---|
| Symlinks | See `raw/SYMLINK_REGRESSION.command` | `raw/SYMLINK_PROBE.exit`, `raw/SYMLINK_REGRESSION.exit` |
| Takeover full regression in sandbox | See `raw/FULL_REGRESSION.command` | `raw/FULL_REGRESSION.exit` |
| Targeted regression, Windows native process | `python -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short --basetemp=<FIXTURE>/target tests/test_week6_detector_backends.py tests/test_week6_training_matrix_and_freeze.py` | `raw/TARGETED_FINAL.exit` |
| Full regression, Windows native process | `python -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short --basetemp=<FIXTURE>/full tests` | `raw/FULL_FINAL.exit` |
| OpenVINO integration | `python -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short --basetemp=.tools/v104-openvino-codex tests/test_week6_detector_backends.py -k openvino` | `raw/OPENVINO_FINAL.exit` |
| Isolated OpenVINO retry | Same pytest test with `--basetemp=.tools/v104-openvino-retry` and CPU thread caps, after the native parity and RT-DETR runs | `raw/OPENVINO_RETRY.exit` |
| Actual trainer | `python -B -u reports/audits/week6/v10_4_codex_handoff_20261219/raw/verify_trainer_fixture.py reports/audits/week6/v10_4_codex_handoff_20261219/raw/TRAINER_MATRIX.json` | `raw/TRAINER_MATRIX.exit`, `raw/TRAINER_MATRIX_SANDBOX.exit` |
| Real backend parity only | `python -B -u scripts/week6/verify_and_benchmark_v10_4_backends.py --artifact-dir <FIXTURE> --output-dir reports/audits/week6/v10_4_codex_handoff_20261219/raw --parity-only` | `raw/NATIVE_FINAL.exit` |
| Sequential parity retry after the full suite | Same parity-only command with `--output-dir` set to `reports/audits/week6/v10_4_codex_handoff_20261219/raw/parity_retry` and CPU thread caps | `raw/NATIVE_RETRY.exit` |
| Isolated RT-DETR CPU retries | `python -B -u -X faulthandler reports/audits/week6/v10_4_codex_handoff_20261219/raw/verify_rtdetr_fixture.py <freeze-or-replay> <RECEIPT>` | `raw/RTDETR_freeze.exit`, `raw/RTDETR_replay.exit` |
| Git patch whitespace check | `git diff --check` | Recorded in `RUN_MANIFEST.json` |

The native Windows pytest process used a fresh fixture path for each suite. The trainer used a temporary synthetic dataset and CPU with two PyTorch threads. Paths in raw logs may be redacted for handoff. The optional export dependencies were injected using process-local `PYTHONPATH` only for the OpenVINO and native parity commands. The latter received a scratch copy of the eight SHA-256-checked artifacts and three engine metadata sidecars. Original models and metadata stayed in place.
