# Fresh ARC-AGI-1 subset for M12

Unmodified source examples from François Chollet's original Abstraction and
Reasoning Corpus, Apache License 2.0.

- Upstream: https://github.com/fchollet/ARC-AGI
- Pinned source commit: https://github.com/fchollet/ARC-AGI/tree/399030444e0ab0cc8b4e199870fb20b863846f34
- Original license: [LICENSE](LICENSE)
- Integrity manifest: [manifest.json](manifest.json)

The fixed selection was made from full directory filenames before reading
labels: training indices `[12,36)` and evaluation indices `[36,72)`, sorted
lexicographically, zero-based, from 400 paths in each split. The first 12
training and first 36 evaluation files belong exclusively to M11. No source
paths, task IDs or raw task-file hashes overlap M11. Near-duplicate semantic
patterns are not ruled out by exact hash disjointness. The 24 development
files were retrieved first; the 36 evaluation files were retrieved only
after the M12 solver and its development-only tuning were frozen. The
manifest reproduces upstream Git blob IDs and SHA-256 over exact raw bytes.

The original evaluation outputs are public. This is not a hidden ARC
competition test or a representative/full ARC benchmark. The search
receives only train examples and test inputs. Task names, where present,
are ignored. Apache-2.0 governs these third-party data files independently
of the PromptWorks code license; no affiliation or original authorship is
claimed.
