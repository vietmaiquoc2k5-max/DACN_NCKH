# Supplier lineage

The [supplier README](https://github.com/gaia-solutions-on-demand/DFireDataset#-download-links) links original images/labels and pre-split releases. No checksum-bound original supplier archive was located in the inspected workspace. Supplier terms and third-party source credits require separate review.

Project history: 341b80ca265de6f7a602a0c14e45d76225a4ee5b changed the earlier Val=Test YAML assignment and introduced a local split script. The recorded audit at 1e76b21d099e56fe5bc4ef9b7afc0ae09f197a57 describes 2,153 Val assets and zero cross-split MD5 duplicates at that time. Today Val adds 2,547 file entries relative to that recorded count, and 2,547 are same-name, same-byte Train hits.

Root cause NOT_ESTABLISHED. This is evidence of a local configuration history and a current inventory discrepancy. Neither supplier-origin nor a specific copy, augmentation, cache or restore process is established. No original archive downloaded and no preparation script with data writes executed.
