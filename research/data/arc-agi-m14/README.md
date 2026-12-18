# M14 fresh original ARC-AGI subset

Source: François Chollet, [ARC-AGI](https://github.com/fchollet/ARC-AGI),
commit [399030444e0ab0cc8b4e199870fb20b863846f34](https://github.com/fchollet/ARC-AGI/tree/399030444e0ab0cc8b4e199870fb20b863846f34).
The original dataset is Apache License 2.0; see the unmodified [LICENSE](LICENSE).
Every task file is unmodified upstream bytes.

Selection: sort upstream task paths lexicographically within each directory;
take zero-based slices `training[60:84]` and `evaluation[108:144]`.
The selection was fixed from upstream tree metadata before reading any
M14 task content. Development files were fetched first; the 36 evaluation
files were fetched only after freezing the solver. These slices are
disjoint from M11/M12/M13 by path, task ID and raw file SHA-256, not
necessarily by conceptual task family. The data are public, independently
authored, and do not constitute a hidden benchmark or independent review.

The [manifest](manifest.json) records original Git blob SHA-1, byte count and
SHA-256 for 60 tasks and the copied license. The pinned loader checks
these values and prior manifest pins. Only demonstrations and query
inputs are supplied to the solver. Query labels score fixed predictions.
The warm bank is frozen from development demonstration-verified
programs; no query labels select bank entries and no locked task can
update the bank.
