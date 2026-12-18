# Full regression V9
Final source: audited head 96ee19434da344484dea632539fc2ad38b1be549 and the four working-copy SHA-256 entries in RUN_MANIFEST.json.

Native command: \`.\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests\`. Start 2026-12-18T09:10:32.9228604Z, end 2026-12-18T09:15:59.2210705Z. **5 failed, 1246 passed, 9 skipped, 1 warning, 83 subtests passed in 322.67s (0:05:22)**. Process exit **1**. See FULL_REGRESSION.log. Windows symlink probe returned WinError 1314. No security setting was changed and no assertion was weakened.

First run under the managed sandbox: 5 failed, 1216 passed, 10 skipped, 1 warning, 30 errors, 81 subtests passed in 354.69s (0:05:54), exit 1. Thirty fixture errors occurred while creating temporary ssh-keygen public keys (exit 255, Bad file descriptor). The follow-up trust-only run outside the sandbox returned 29 passed, 1 skipped in 10.06s, exit 0, and the final full native run supersedes the sandbox run for evaluation. Keep both logs for audit. Fixture keys supplied no production authority.
