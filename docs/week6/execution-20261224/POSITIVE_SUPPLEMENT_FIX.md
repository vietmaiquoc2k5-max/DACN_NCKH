# Week 6 — POS_07 supplement submission fix

This is a publication summary of the supplement fix. See [the execution handoff](CLOSURE.md) for the latest outcome.

## Issue and fix

At the start of the investigation, the stored history showed the locked review and supplement assignment. The earlier click had not produced a committed supplement, and the available logs did not establish where that click failed. Fixture reproduction established that field input could disappear on a fresh session and that unhandled SQLite errors could escape the submission handler.

The Studio now saves a per-assignee draft before validating a submission, restores it after reconnect, and reports validation or storage errors. The draft preserves the observation, frame selection and evidence reference. The reviewer confirms the viewing and independence attestations for each new session. The submission transaction writes the audit and clears the saved draft together. A task-state check inside the transaction prevents duplicate submissions. The locked source review stays intact.

Later read-only evidence confirmed that **Audit #296** recorded the POS_07 supplement and **Audit #298** retained it as a reference. The independent-receipt review explains the remaining evidence requirements.

## Verification

Fixture coverage included the valid source-frame boundary, an out-of-range frame, reviewer authorization, fresh-session draft restoration, transaction rollback, concurrent duplicate submission and the audit history. The original targeted run reported **23 passed and 4 subtests passed**, exit 0. The historical full run reported **1,393 passed, 20 skipped and 92 subtests passed**, exit 0. Those figures are from the earlier supplement-fix snapshot. The publication run separately covers the current changes.

The publication-targeted supplement and canonical-policy regression on the reviewed source completed with **13 passed and 7 subtests passed**, exit 0. Evidence log SHA-256 is \`790cc0bb4e0533ae85d37cb7dc15a5d2f5d6433fdd6a7aede35872b5e9b19611\`.
