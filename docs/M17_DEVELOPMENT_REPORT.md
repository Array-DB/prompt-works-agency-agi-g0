# M17 development report — initial checkpoint

Status: incomplete experimental kernel; promotion rejected. No runtime admission or live LLM calls.

Parent: f16fb0e092362d74a2a7c7645f864954f4a51824
Test-first commit: 14201776675bb55fcc441c247b8a2a3211a926ed
Kernel commit: 1a66f22ea77551f89bd161fdd9977f957f74b613

Only new files have been added. Historical M16 report records 317 passing tests; neither that suite nor the new seven tests has been executed in this session. Tests were committed before implementation, but a red/green run has not been observed.

The kernel validates bounded integer expression trees, recursively evaluates supplied nodes, checks intermediate magnitude and final oracle equality, and retains hash-linked success/failure evidence. It is not a relational ARC solver, independent intermediate semantic verifier, discovery engine, family transfer engine or CEGIS implementation. The oracle is for offline fixtures only, not a held-out solver input. Hash chains require an externally pinned head for tamper detection against full-chain rewriting.

Reproduction from a local checkout (Python 3.11+):
    PYTHONPATH=src python -m unittest discover -s tests -q
    PYTHONPATH=src python -m unittest discover -s tests -p test_m17_decomposition.py -v

Remaining: baseline execution and historical replay; typed relational decomposition discovery; abstraction and constraint propagation; recursive synthesis; counterexample-guided recomposition; selective qualified family inheritance; shared metering including acquisition and verification; six-arm and historical comparisons; independently authored held-out corpus with frozen manifests and solver; deterministic evidence replay. No evaluation or promotion claim is made. Do not merge into main.


## Verified integration checkpoint — 2026-12-18

Source checkpoint: 943848f086e87d3997e802ac7f5e8c4650dd2b55.
Offline regression run 50353529741, job 155336746686: baseline 317 tests (403.530s), M17 45 tests (2.615s), full 362 tests (407.730s), all OK.
Integration run 50353529892, job 155336746870: success, 20 arms, fixture-only evidence digest 9a37cde33a9b722180689052c9ee21fcf94b4be8f5da59fb46a2af537c11108b.
Shared acquisition, qualification and conservative standalone modeled cost ledger exercised. Historical fixture is not independent held-out evidence.
Outstanding: independently authored task acquisition, final solver freeze, native intermediate qualification and recursive transfer completeness, physical resource accounting, provenance entry positive-path validation and fresh-process reproducibility.
No capability promotion. No merge or live provider calls. M17 remains experimental.
