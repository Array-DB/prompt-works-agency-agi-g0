# M15 fresh original ARC-AGI subset

Source: François Chollet, [ARC-AGI](https://github.com/fchollet/ARC-AGI),
commit [399030444e0ab0cc8b4e199870fb20b863846f34](https://github.com/fchollet/ARC-AGI/tree/399030444e0ab0cc8b4e199870fb20b863846f34).
The original dataset is Apache License 2.0; see the unmodified [LICENSE](LICENSE).
Every selected task file is unmodified upstream bytes.

Initial selection by lexical filename offsets: training [84,108),
evaluation [144,180), zero-based, fixed before task contents. The
first 12 development slots are source acquisition and the last 12
are calibration. The evaluation files were retrieved after solver freeze.

**Integrity correction:** The pinned loader rejected training file
`40853293.json` before any M15 locked solver run, because its raw bytes
(SHA-256 `fc5436bdcbc0e8e85f97b3bc8da562a892700148c7a9d6c2c0ce86e65eda6133`)
exactly duplicate M11 evaluation file `070dd51e.json` despite a different
filename. Exclude it and replace its acquisition slot (index 7) with
`47c1f68c.json`, the first unused source-blob identity starting at
training index 108. This correction was made from Git blob metadata
and hashes, not task labels or performance. The original acquisition
and calibration slot order is preserved in the manifest. The solver,
threshold rule, and all 36 evaluation filenames remained unchanged;
the complete development acquisition/calibration and evaluation
were rerun. The duplicate invalidates initial development work
comparisons as independent data results; report the corrected run.

The [manifest](manifest.json) records original Git blob SHA-1, byte count and
SHA-256 for 60 tasks and the copied license. The pinned loader checks
these values, prior manifest pins and disjointness by path, task ID and
raw bytes from M11/M12/M13/M14. Conceptually related tasks may still
occur across slices. These are publicly available independent task
authors, not a hidden leaderboard or independent third-party review.

Prior M14 pinned development talents and fresh M15 acquisition
demonstrations form the bank. Only the separate 12 calibration tasks'
query labels can fit the calibration and arbitration policy. Locked
task labels score fixed predictions; no locked task can change the bank,
threshold or route policy.
