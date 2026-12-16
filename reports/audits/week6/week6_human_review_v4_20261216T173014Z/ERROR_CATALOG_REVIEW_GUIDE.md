# Error Catalog Review

Run from the project PowerShell:

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

1. Open http://127.0.0.1:8501 and sign in with your existing annotator account.
2. Select **Error Catalog Review**. Filter by video, split, review state, PTS status, or prediction class. Select an Error ID or move with **Previous candidate** and **Next candidate**.
3. Choose **Verify and open original evidence**. This hashes source bytes and the archived still before displaying them. The player opens a short context around archived PTS. If the source codec does not play in your browser, use the existing CLI `python -m scripts.week6.inspect_m0_candidate --case ERR_034 --play`. A PTS HOLD means the displayed time and archived frame require reconciliation.
4. Where no box artifact exists, the display shows `BBOX_UNAVAILABLE` beside the original still. The three contact sheets are in the local temp directory `FireWatch-Week6-V4-20261216T173014Z` for owner review. They are excluded from Git publication because the original footage may contain identifiable details. The original prediction is the archived class/confidence summary. Box coordinates and track IDs are unavailable for this archive.
5. Record an independent decision, reason (or `UNKNOWN`), notes and evidence reference. **Save Draft** appends a revision. Open the same Error ID to resume. **Submit Review** locks the review after explicit confirmation, subject to evidence and PTS checks. An FN submission requires independently aligned GT and separate missed-event evidence outside this archive.
6. **Export my provisional reviews** downloads the current account's receipts. This can include reviewer-authored notes. Treat it as private and share through the project protocol. Progress counts appear at the top of the page.

The M0 store uses a separate SQLite file in the Studio private directory. A first explicit write creates its schema; opening the page leaves the store absent if it does not exist. The Studio presents original technical evidence and the current account's review. Other reviewer payloads and preliminary hypotheses are absent.
