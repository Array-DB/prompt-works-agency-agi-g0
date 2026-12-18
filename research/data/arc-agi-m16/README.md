# M16 original ARC-AGI subset

Source: https://github.com/fchollet/ARC-AGI
Commit: `399030444e0ab0cc8b4e199870fb20b863846f34`
Source tree: `404585f14e148f2315aaa566b2179a4d528cecfa`
License: Apache-2.0; original `LICENSE` retained verbatim.

The 24 development and 36 evaluation JSON files are the unmodified upstream
bytes. Selection was fixed before retrieving any new task content: sort
training and evaluation metadata by path, start at zero-based training 108
and evaluation 180, exclude the union of prior M11–M15 task paths, stem IDs and
Git blob SHAs, and exclude repeated identities within the new selection.
Training `47c1f68c.json` was skipped because M15 already used it. No other
metadata exclusion was required. The first 12 development tasks are acquisition
and the last 12 calibration. Development files and original license were
fetched first. The solver, benchmark protocol and CLI SHA-256 values were
recorded before retrieving any of the 36 locked evaluation payloads.

`manifest.json` pins every length, SHA-256 and original Git blob identity.
The release pin in `family_manifest.py` is
`86aceea0beba7a0ae838729645a2fe91fa2e8a9887bd31246ab511e8047ceddf`.

This is a non-overlapping raw-file subset of independently authored, public
ARC tasks, not a private test corpus or a claim that near-duplicate semantic
patterns or prior model exposure have been excluded. The frozen bank is
acquired only from development demonstrations, and development labels are
used only for calibration and descriptive scoring. Locked query labels are
only used for scoring after predictions are fixed. No updates based on locked
performance are allowed. Source data is not redistributed under the project's
PromptWorks license.
