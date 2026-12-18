# ARC-AGI-1 source subset for M11

These are unmodified example files from the original **Abstraction and Reasoning
Corpus** by François Chollet, licensed under Apache License 2.0.

- Upstream: https://github.com/fchollet/ARC-AGI
- Pinned source commit: https://github.com/fchollet/ARC-AGI/tree/399030444e0ab0cc8b4e199870fb20b863846f34
- Original license: [LICENSE](LICENSE)
- Integrity and selection manifest: [manifest.json](manifest.json)

The subset was selected mechanically: the first 12 lexicographically sorted
filenames in `data/training` and the first 36 in `data/evaluation` (out of 400
in each directory), before reading task labels or running the search. Every
original blob ID and SHA-256 is recorded. Source bytes and paths are unchanged;
only their enclosing directory and manifest are new.

The original evaluation outputs are publicly available. This is a fixed
public evaluation subset, not a secret or independently administered ARC
competition test, and it is not representative of the full benchmark.
The executable search is given only task demonstrations and test inputs;
original test outputs are used by the scorer, never by search.
The optional upstream task name metadata is ignored.

Apache-2.0 applies to the upstream ARC data, independently of the PromptWorks
code license. This repository does not claim authorship or affiliation.
