# tests/gold/ — synthetic verifier-test fixtures (NOT model outputs)

These files were written by the orchestrator only to self-test the showcase harness (`./run_showcase.sh smoke`, no GPU).
They are **not** outputs of stock Inkling-2-Mini or of Inkling-Mythic-Create and must never be presented as such.
None of them appear in `gallery/`, which contains only real, unedited model outputs.

- `src/`   — reference solution scripts for each prompt.
- `ours/`  — reference answers built from `src/` (expected: all PASS; the local smoke test gave 23/23).
- `stock/` — deliberately broken variants (expected: all FAIL; the local smoke test gave 0/7), to exercise the FAIL paths.
