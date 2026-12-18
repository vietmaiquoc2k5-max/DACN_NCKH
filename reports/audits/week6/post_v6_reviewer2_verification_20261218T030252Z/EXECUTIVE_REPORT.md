# FireWatch Week 6 ? Post-V6 Reviewer 2 audit

- Audited branch \`week6/technical-closure-20261208\`. Local HEAD and GitHub branch SHA at preflight \`0910d614390c509574e794821e906740312eaa1c\`.
- Read 40 V6 committed artifacts and compared 46 manifest-declared source/artifact checksums against Git blobs. Mismatches: none. The V6 run and its publication commit remain distinct.
- The requested set has 7 SUBMITTED heads (VN_NEG_01, VN_NEG_03, VN_NEG_21, VN_NEG_42, VN_NEG_44, VN_NEG_52, VN_NEG_53) and 7 DRAFT heads (VN_NEG_43, VN_NEG_45, VN_NEG_46, VN_NEG_47, VN_NEG_49, VN_NEG_50, VN_NEG_51). Current source and pinned SHA agree for 14/14, latest revision audit matches stored payload for 14/14.
- All current negative review heads by slot/status (includes videos outside the 14): [['annotator_01', 'DRAFT', 2], ['annotator_01', 'SUBMITTED', 13], ['annotator_02', 'DRAFT', 8], ['annotator_02', 'SUBMITTED', 7]].
- Interval results (both slots, event and uncertain): {'PTS_MATCH_ESTIMATED_STORED': 3, 'SOURCE_PTS_MATCH': 16}. See CSV for native frame ordinals and ticks. This checks stored timing, not interpretation of the scene.
- 13/13 V6 submitted rows, 153/153 prior Studio audit rows, and 64/64 M0 revisions are byte-equivalent by SQL row comparison. Original VN_NEG_44 and VN_NEG_45 submissions are preserved.
- Observed negative agreement on locked records: VN_NEG_01, VN_NEG_03. Locked disagreements: VN_NEG_42, VN_NEG_44, VN_NEG_52, VN_NEG_53. No adjudication or approved consensus. A pair can agree descriptively without meeting the independent-round contract. Reviewer 1 missing on VN_NEG_21.
- Historical V6 technical supply: 19044.435984 s across 60 ledger rows. Provisional duration from matching locked negative heads: 3909.133333 s (35.100000 s within existing Gate cohort). These are inspection figures. Scientifically admissible exposure: 0.000 s of 18,000 s; FAR undefined.
- Gate rerun returned exit 0, science status **BLOCKED**, \`phase_3_eligible=false\`, 0/5 positives and 0/13 negatives accepted. The official validator used pinned committed inputs; the SQLite snapshot was inspected separately.
- MT1 BLOCKED, MT2 BLOCKED, MT3 BLOCKED, MT4 NOT_VERIFIED, MT5 PARTIAL. V6 evidence supplies unchanged technical context. This run made no training, benchmark, full regression or Phase 3 attempt.

VN_NEG_44: both heads are SUBMITTED and record FIRE and SMOKE, with different boundaries. Reviewer 2 stored FIRE 143.960?152.960 s and SMOKE 169.960?234.960 s. Reviewer 1 stored FIRE 143.960?151.960 s and SMOKE 173.520?236.960 s. VN_NEG_45: Reviewer 2 has a DRAFT at revision 1 with SMOKE 35.320?49.960 s. Reviewer 1's locked SMOKE interval is 36.000?45.960 s. The VN_NEG_45 draft remains open. A locked comparison requires a submission.

The package contains no database, notes, registry identifiers, or access credentials. Keep the audit with authorized owners/adjudicators while blinding is active.
