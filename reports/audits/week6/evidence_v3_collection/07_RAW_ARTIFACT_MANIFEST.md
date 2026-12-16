# Raw artifact manifest

## GitHub Actions run #123

**VERIFIED** values below are reported by the GitHub API for run `49502051768` and commit `e3c72f72dbc5347bc789cca8e3f80099751637c9`. The archives were listed as `expired=false` and expire 15/03/2027 15:54:29 UTC+7. The digest is GitHub metadata, not a recomputation. Archive bytes and ZIP members were **NOT_AVAILABLE** through the anonymous download endpoints, which returned HTTP 401.

| Artifact | ID | Bytes | Created UTC+7 | GitHub SHA-256 | Download |
| --- | --- | ---: | --- | --- | --- |
| `week6-ubuntu-pytest` | 16860421581 | 9627 | 15/12/2026 15:59:06 | `b16f5e6dab7de1fde4a21def9774762999b30e57151c530008e99c2f8eb54387` | [ZIP API](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/actions/artifacts/16860421581/zip) |
| `week6-windows-pytest` | 16859768577 | 18548 | 15/12/2026 15:57:49 | `7a4f8a6634b6a09c8d212b3e71138f9281463c9aad57ddcb3c51f1671673d241` | [ZIP API](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/actions/artifacts/16859768577/zip) |

Expected artifact names from workflow source are `week6-ubuntu.log`, `week6-ubuntu.xml`, `week6-windows.log` and `week6-windows.xml`. Individual ZIP member presence, sizes and hashes are **NOT_VERIFIED**. [Artifact listing API](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49502051768/artifacts)

| Raw endpoint | Access | Result |
| --- | --- | --- |
| GitHub Actions run, job and artifact metadata | HTTP 200 | VERIFIED; fields transcribed in [02](02_GITHUB_ACTIONS_RUN_123.md). |
| GitHub check-run annotations | HTTP 200 | VERIFIED; both jobs report process exit 1. [Ubuntu annotations](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/check-runs/152394705438/annotations) · [Windows annotations](https://api.github.com/repos/vietmaiquoc2k5-max/DACN_NCKH/check-runs/152394704926/annotations) |
| GitHub run and job log download APIs | HTTP 403 | NOT_AVAILABLE. |
| Public job HTML, then advertised per-step log URLs | HTTP 200 for job HTML; 404 for tested step-log URLs | Step log contents NOT_AVAILABLE. |

## Existing local files

**VERIFIED** bytes and SHA-256 calculated from the existing files. Times are last-write timestamps in UTC+7 on 15/12/2026. Use the `%TEMP%` directory mapping in [Local test evidence](05_LOCAL_TEST_EVIDENCE.md). These files were read in place and were not copied or overwritten.

| Source | File | Bytes | Time | SHA-256 |
| --- | --- | ---: | --- | --- |
| baseline | pytest.log | 4311 | 15:46:03.458 | `443e637c4d23ff68da43e7246ea2051b83f91e4ce488440ba926974e8788f0c9` |
| baseline | junit.xml | 4332 | 15:46:03.113 | `ee7423efb1aaa47771912c38f8deec263c3a8f7693744b1c528c7f2934840fbd` |
| targeted | pytest.log | 5290 | 15:47:33.466 | `c92d0eb75b90caf52167b57d57b20ed499dce3488b86465079516a659334d342` |
| targeted | junit.xml | 5514 | 15:47:33.019 | `88331317aaa7d6f801b030e23840f5feb6c50fb6167e2127c2aa116981410c3a` |
| lifecycle | pytest.log | 2599 | 15:47:18.789 | `dde51e9324db4b69098f0b1338562637cdcf8ade826d638e33e5033ba54026d7` |
| lifecycle | junit.xml | 1997 | 15:47:16.465 | `892fc7005959a00f003f8659127e7ba2081a02927b83ccef9659f4c8adc2e8da` |
| direct | pytest.log | 51722 | 15:47:33.597 | `160f750c5f97b672d617d8826feeae91e2cea44111d73af8004e24995b34ef95` |
| direct | junit.xml | 60188 | 15:47:33.275 | `483a74c9dcfd69d405948e36d6cc452761cbb022aa0ce918a0a3ee44484a11ed` |
| regression | pytest.log | 77391 | 15:48:01.159 | `6ec53c0d49f76010e24c3166a086271a608b3faa7e57426ccecc2f4c641ebe9b` |
| regression | junit.xml | 90245 | 15:48:00.790 | `1ace91151304cb19b19aacf09d673aa8f9ba52f8fdeaf9c39b69827462887bee` |
| Saved implementation review diff | `%TEMP%/firewatch-g2-p2-v3-a2f24815acb5412298a22bec350083e2.patch` | 12050 | 15:48:27.168 | `3ed6509337fcfad0051695e2251f5ac38069e290b437a56a5997f439e0d3d689` |

Committed V3 review report blob `c96bbd7a6a175c3de4de9ee686cf79b72421cefc`, size 16,371 bytes, at the target commit. The report is a narrative artifact. Its local test totals were checked against the logs and JUnit above, and its pre-commit statement that GitHub CI V3 was unrun is historical.
