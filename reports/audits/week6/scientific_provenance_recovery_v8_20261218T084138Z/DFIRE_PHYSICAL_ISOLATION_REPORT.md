# Physical isolation and near-duplicate screen

OpenCV 5.0.0; decoded fingerprint uses dimensions and BGR8 bytes, ignoring EXIF orientation. pHash uses a 32×32 grayscale DCT, median threshold and 64 bits, excluding the DC coefficient. Five disjoint bands guarantee one exact band at radius ≤4. 93,537 cross-split non-byte-identical candidates; counts by radius {'0': 11082, '1': 687, '2': 27887, '3': 3251, '4': 50630}.

Radius four is a conservative review-screening cutoff chosen before scanning, not a scientific acceptance threshold. No threshold tuned on Test outcomes. Uniform or similar scenes may collide. The separate decoded-pixel calculation found the same cross-split counts as raw equality. Zero additional near pairs have verified same-source lineage. The queue samples up to 12 candidates per split combination and records normalized BGR pixel deltas for representative screening; no files merged.
