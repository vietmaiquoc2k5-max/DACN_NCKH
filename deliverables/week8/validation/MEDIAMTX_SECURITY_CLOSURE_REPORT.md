# MediaMTX Old Key Retirement Verification & Security Closure Report

- **Source SHA (Audit):** `1fb3ce73b31b7e07bb74cf6663431b2718498f78` (`Document Head`: `521d01fd31aff0b028dda9fa3e3cf4365065d1bf`)
- **Audit Time (UTC):** `2026-12-05T16:25:03.1293826Z`
- **Historical Exposed Certificate SHA-256:** `49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6` (`cfb69aac`, removed from tree in `2354f627`)
- **Private Key Inspection:** `false` (no private key content was read or printed)
- **Scientific Gate:** Unchanged (`BLOCKED`, `OP = PROVISIONAL`, `MT5 = PARTIAL`)

---

## 1. Local Environment Inventory (`NOT_FOUND_LOCALLY`)

Checked the local Windows workstation and all 4 project worktrees (`DACN_NCKH`, `DACN_NCKH_week8_closure`, `DACN_NCKH_week8_rc`, `DACN_NCKH_week8_final`):
- **Running processes (`mediamtx|nginx|caddy|haproxy|traefik`):** `0`
- **Windows services:** `0`
- **Docker containers:** `DOCKER_NOT_INSTALLED`
- **Listening ports (`8554, 8322, 8888, 8889, 9997`):** `0`
- **`MTX_*` environment overrides:** `0`
- **Windows Certificate Stores (`CurrentUser\Root`, `CurrentUser\My`, `LocalMachine\Root`, `LocalMachine\My`):** `0` matches for `49033b7d...` or `mediamtx`/`firewatch`
- **Tracked `docker-compose.yml`, `scripts/`, `src/` references:** `0` matches (`git grep` exit `1`)

### Local Untracked Certificates Inspected (Public X.509 Metadata Only)

| File | SHA-256 Fingerprint | Subject | Matches Historical (`49033b7d...`) |
|---|---|---|---|
| `DACN_NCKH_week8_closure\auto.crt` | `75055f1d27175b5b4120f2e0f25c57119659770490b2db41ca1e4b64cdb90411` | `CN=mediamtx` | `false` |
| `DACN_NCKH_week8_rc\auto.crt` | `c0811685845786c3c940249e676ebdce978b51a752380a6837744ffa01b61bc9` | `CN=mediamtx` | `false` |
| `DACN_NCKH_week8_final\auto.crt` | `6c2ed49bb050261fd24c88364f3cc4cd6eb86fca640025343493dc05cfca558b` | `CN=mediamtx` | `false` |
| `v6_staging_3643d511\secrets\staging.crt` | `b50de70411263c73ddbc8e25d0a51859781fcaeb3ee1d2b989479d819885cc21` | `CN=firewatch-loopback-v6` | `false` |

---

## 2. Staging TLS, RTSP Publish/Read & `.gitignore` / ACL Verification

- **Staging TLS:** `V6_STAGING_EXECUTION_RECEIPT.json` verified TLS 1.3 loopback handshake with `staging.crt` (`b50de704...`, valid `2026-11-30T11:39:48Z` to `2026-12-07T11:44:48Z`). `staging.key` ACL is restricted to `NT AUTHORITY\SYSTEM:(I)(F)` and `THIENUI\thien:(I)(F)`.
- **RTSP Publish/Read:** 4-stream RTSP publish/read verified on `cd404ea4` (`7200.384s` soak, `0` H.264 errors, `0` MediaMTX discards; runtime unchanged at `1fb3ce73`).
- **MediaMTX Security Unit Tests:** `pytest -v tests/test_week7_mediamtx_security.py` → `8 passed in 7.32s` (exit `0`).
- **Git Hygiene:** `git ls-files "*.key" "*.crt"` is empty; `git check-ignore -v` confirms `auto.key`, `auto.crt`, and `.tools/` are ignored.
- **Note on local untracked `auto.key`/`auto.crt` ACLs (`COMPLETED`):** All 6 unused local `auto.key`/`auto.crt` files (`DACN_NCKH_week8_closure`, `DACN_NCKH_week8_rc`, `DACN_NCKH_week8_final`, which inherited `BUILTIN\Users:(I)(RX)` and did not match `49033b7d...`) have been safely deleted with `Remove-Item -LiteralPath` under project manager authorization ([MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json](MEDIAMTX_LOCAL_KEY_CLEANUP_RECEIPT.json)). Staging key/cert (`staging.key` / `staging.crt`) remain intact with least-privilege ACL (`NT AUTHORITY\SYSTEM:(I)(F)`, `THIENUI\thien:(I)(F)`).

---

## 3. Verdict Distinction (`PRODUCTION_NOT_APPLICABLE`, `NOT_FOUND_LOCALLY`, `UNVERIFIED_EXTERNAL_LOCAL_MACHINES`)

- **`production_scope`:** `PRODUCTION_NOT_APPLICABLE` (`USER_CONFIRMED` — project manager confirmed MediaMTX was never deployed to any VPS, production server, or external system).
- **`local_host_verdict`:** `NOT_FOUND_LOCALLY` — verified on this workstation and all 4 local worktrees.
- **`other_local_machines_verdict`:** `UNVERIFIED_EXTERNAL_LOCAL_MACHINES` — local absence on this workstation does **not** auto-pass other team members' personal computers. Any teammate who ever ran MediaMTX locally must complete the checklist in [MEDIAMTX_HUMAN_CONFIRMATION.md](MEDIAMTX_HUMAN_CONFIRMATION.md).

