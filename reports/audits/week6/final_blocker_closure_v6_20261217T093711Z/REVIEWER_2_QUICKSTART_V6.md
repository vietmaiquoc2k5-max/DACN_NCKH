# Reviewer 2 · FireWatch Week 6

Use your own authorized `annotator_02` account. Ask the registry administrator to provision it to a different person from reviewer one, if absent. Share only queue CSVs and their listed media. Keep first-review artifacts, detector summaries and owner reports outside the reviewer handoff.

## Registry operator

Use the same PowerShell environment and Studio configuration as the existing registry. In particular, preserve any existing `GT_STUDIO_CONFIG` and `GT_STUDIO_PRIVATE_DIR` overrides. Confirm the resolved private directory before provisioning. The default in this workspace is `D:\week4_private_human_review`.

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -c "from ground_truth_studio.config import Settings; print(Settings.load().private)"
$reviewerId = Read-Host 'New reviewer ID'
$personId = Read-Host 'Verified stable person ID'
$identityEvidence = Read-Host 'Internal identity-check reference'
& '.\.venv\Scripts\python.exe' -B -m ground_truth_studio.admin create-account --reviewer-id $reviewerId --person-id $personId --role annotator_02 --identity-evidence $identityEvidence
```

Run provisioning locally as the registry operator, after checking the person and only if they lack an authorized account. The command prompts twice for a password of at least 12 characters. The reviewer ID must be 3–64 characters and use letters, digits, underscore, period or hyphen. Reuse the person's verified stable ID. The registry rejects a second account with the same person ID. Keep identity evidence and credentials outside Git.

## Reviewer

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

1. At http://127.0.0.1:8501 sign in with the authorized **Reviewer ID** and password. Select **Negative Review → Toàn bộ video** and open a source in [the blind queue](REVIEWER_2_QUEUE_BLIND.csv). Match source SHA-256. Use **Mở lượt độc lập trắng A/B** for an independent round where required. Confirm the empty editor and record your own observations.
2. The [positive queue](POSITIVE_QUEUE_BLIND.csv) shows the worksheet source and holds conflicted source mappings. Resolve the canonical source with the owner before creating or submitting a Studio review. Confirm the exact source and held-out use.
3. In **Error Catalog Review**, select an Error ID from [the blind M0 queue](ERROR_CATALOG_QUEUE_BLIND.csv). Reviewer two receives source and timeline metadata. Prediction class, score and saved detector summaries are hidden in the page and reviewer-two responses/exports. Test cases remain audit-only. Record independent observations and leave uncertain outcomes provisional.
4. [PTS approvals](PTS_APPROVAL_QUEUE.csv) are for the independent technical approver. Check the hash, presentation ordinal and native PTS receipt. The existing HOLD ledger stays active.
5. To add each event use **Mark Start → Mark End → Add Event** before **Save Draft** or a deliberate **Submit Review**. Review the provenance and attestations before submitting. Only a locked submission offers **Tải bản review để ký độc lập**.

Give the administrator the signed handoff only after authorization. The [trust report](TRUST_ROOT_VERIFICATION_REPORT.md) gives the signing commands. The account and signed production policy still require human provisioning.
