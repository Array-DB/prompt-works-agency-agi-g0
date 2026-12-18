# M13 fresh original ARC-AGI subset

Source: François Chollet, [ARC-AGI](https://github.com/fchollet/ARC-AGI),
commit [399030444e0ab0cc8b4e199870fb20b863846f34](https://github.com/fchollet/ARC-AGI/tree/399030444e0ab0cc8b4e199870fb20b863846f34).
Original dataset is Apache License 2.0; see the unmodified [LICENSE](LICENSE).
These task files are unmodified upstream bytes, not generated tasks.

Selection was fixed by sorting original task paths lexicographically
within their upstream directories, zero-based slices `training[36:60]`
and `evaluation[72:108]`. Those offsets exclude M11 and M12's earlier slices.
Metadata was acquired before reading task contents; the 36 evaluation files
were retrieved only after freezing the M13 solver on the 24 development
files. The upstream dataset is public, and this is not a hidden leaderboard
or independent third-party experiment.

[Manifest](manifest.json) records original Git blob SHA-1, byte count and
SHA-256 for each file and the copied license. The pinned loader checks
both original source integrity and disjointness by path, task ID and raw
hash from M11/M12. Related task families may still exist across slices.

The solver sees the input/output demonstrations and query inputs for
each task but no query output labels. Query labels are used only for
scoring fixed predictions. No cross-task adaptation or admission is
permitted during the benchmark.
