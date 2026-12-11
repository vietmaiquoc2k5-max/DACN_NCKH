# MT4 · Readiness V5

**PARTIAL.** The seed 42 Replay historical pilot measured VN Val +1.58 pp mAP50 and D-Fire Val −3.05 pp mAP50. The pilot missed the +5 pp gain and ≤2 pp loss criteria. Current evidence comprises source inspection, recorded run/config SHA pins and the [read-only checkpoint and replay inventory](raw/mt4_supplement.json).

- `scripts/run_week5_domain_adaptation.py` checks strategy and seed, protocol version and M0/data/config pins before execution. M0 is SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`.
- `src/domain_adaptation/contracts.py` reads the actual backbone module count from the model YAML. Freeze and Replay disable backbone gradients, restore backbone eval mode, exclude frozen tensors from optimizer groups and digest parameters and buffers. The DFL projection remains fixed for all strategies. Verify digest equality and trainable neck/head coverage per run.
- Replay samples `ceil(V/4)` distinct D-Fire Train images for `V` VN Train images. The mixed-epoch share is `ceil(V/4) / (V + ceil(V/4))`. Membership and replay are deterministic per seed. Check stored selections, Train-only scope, input pins and source/scene independence before comparing checkpoints.
- The historical handoff comparison is a Val pilot. Independent Test remains `NOT_RUN`. Model ranking, thresholds, provisional operating point and cohort locks require authorized validation decisions before any Test evaluation.

| Strategy | 42 | 123 | 456 |
|---|---|---|---|
| Full fine-tune | Historical pilot | NOT_RUN | NOT_RUN |
| Freeze backbone | Historical pilot | NOT_RUN | NOT_RUN |
| Freeze + D-Fire Replay | Historical pilot, failed target | NOT_RUN | NOT_RUN |

For each approved run use `scripts/run_week5_domain_adaptation.py` with an approved `--dataset-manifest`, compatible `--protocol`, explicit `--strategy` and `--seed`, a new `--output-dir`, and the resource `--budget-receipt`. Log source, dataset, split, configuration, initial and final SHA, run ID and exit. Compare Val with the same baseline evaluator and operating point, lock the chosen strategy, and audit held-out independence before an authorized Independent Test.

The seed 42 archive records identical pre/post frozen-state digests for Freeze and Replay (cdc2c0fb7ea1d5ded905e37ac4a6a81ef184c20f79aba6343d6162015f3a1f05). Live checkpoint hashing matched the three recorded SHA pins. Replay selected 147 D-Fire Train items for 585 VN Train items, or 20.08197% of presentations. Historical training-source provenance remains unverified.
