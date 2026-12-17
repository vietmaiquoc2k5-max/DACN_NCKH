# Trust root · review signature quarantine

V6 adds an author-only signing statement for locked Studio reviews. It binds submitted revision, own identity/person and slot, source SHA-256 rehashed against the catalog, and payload verified against the submission audit. The verifier checks detached OpenSSH Ed25519 signatures over canonical JSON, an expected policy digest, distinct account/person/key, authority slot, revocation, policy expiry, authoritative head and approved Val source/lineage pins. Tests use fixture keys and exercise signer reuse, tampering, wrong source, stale head, revoked identity and policy mismatch.

The trusted policy is provisioned by an authorized operator outside the pair under review. A self-chosen digest supplies no production authority. The policy schema is `firewatch-week6-review-v1`. It binds `protocol_sha256`, `split_manifest_sha256`, `checkpoint_sha256`, `expires_at`, `approved_sources` (split, kind, source_sha256, duration_seconds) and `reviewers` (person_id, slot, public_key, revoked). The authority publishes an independent pin and a head snapshot (array of video_id, slot, review_id and revision) through its trusted operational process. Revocation is evaluated against that pinned registry. Production policy lifecycle, freshness distribution, rotation and rollback controls remain blocked pending authority provision. Current unsigned Studio reviews stay unsigned.

On an approved private workstation, the human reviewer downloads their own statement and uses their own private key. Replace the placeholder policy digest only with the approved independent pin. Keep statements, keys and signatures outside Git.

```powershell
& '.\.venv\Scripts\python.exe' -m scripts.week6.stage_signed_review_pair prepare statement.json APPROVED_POLICY_SHA256 signing_bytes.json
ssh-keygen -Y sign -f reviewer_private_key -n firewatch-week6-review-v1 signing_bytes.json
& '.\.venv\Scripts\python.exe' -m scripts.week6.stage_signed_review_pair verify reviewer_a.json reviewer_a.sig reviewer_b.json reviewer_b.sig approved_policy.json verified_heads.json quarantine_receipt.json APPROVED_POLICY_SHA256
```

The last command is for the trusted operator, with each signature corresponding to its own statement’s prepared bytes. It creates a new quarantine receipt and refuses overwrite. It cannot create consensus or Gate acceptance.
