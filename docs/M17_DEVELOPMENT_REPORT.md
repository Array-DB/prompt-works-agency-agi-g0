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
