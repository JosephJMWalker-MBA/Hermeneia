# Six baseline Hermeneia test failures — read-only investigation (2026-12-04)

Baseline: `main` at `5f09aa9` and this branch, full suite, 6 failed. Nothing in the
repository was changed to make these pass. Scratch-only installs were used for diagnosis.

## Result: all six are test-environment dependencies, not product defects

| Tests | Cause | Evidence |
|---|---|---|
| `test_r251_proposal_mode.py::test_the_legacy_prompt_is_byte_identical_to_the_golden_capture[legacy, governed, proposal]` | The golden fixture builds two synthetic PDFs with PyMuPDF. The PDF bytes embed `/Producer (MuPDF x.y.z)`. Document IDs are content hashes, so the Observation IDs and the fixture's `ORDER BY page, paragraph, sentence, id` tie-break depend on the MuPDF version. That decides which Observations receive the three Interpretations, and therefore the INTERP IDs and source-role labels in the prompt. Only those three prompt lines differ. PyMuPDF is unpinned (`requirements.txt`, `pyproject.toml`). | `capture_prompt.py` captures the legacy prompt. The golden reproduces byte-for-byte **only** with `pymupdf==1.27.2.3` (MuPDF 1.27.2). These all differ: 2.2 and 2.1 (MuPDF 1.28.6), 2.0 (1.28.5), 1.28.2, 1.27.1, 1.26.7, 1.26.4, 1.26.0, 1.25.5. |
| `test_blueprint_proposal_live_protocol.py::test_scripted_ceiling_reproduces_and_reaches_generation_ready` | The same PDF-byte dependency: the recorded prompt and census hashes differ. | Passes with `pymupdf==1.27.2.3`. |
| `test_corpus_scope_boundary.py::test_generate_stores_observation_source_role_in_generation_parameters`, `::test_non_primary_generate_prompt_contains_source_role_warning` | The tests need the `ollama` package importable. It is declared in `requirements.txt` and the `ollama`/`providers` extras, not in the base install. Without it the "Meta" participant is reported unavailable (409) before the patched generator is reached. | With `ollama` importable and `pymupdf==1.27.2.3`: `test_r251…golden`, `test_corpus_scope_boundary.py` and `test_blueprint_proposal_live_protocol.py` give 51 passed. |

Reproduce, with the scratch toolchain:

```bash
pip install --no-deps --target /tmp/mu pymupdf==1.27.2.3
pip install --target /tmp/ol ollama
PYTHONPATH=/tmp/ol:/tmp/mu python -m pytest tests/test_r251_proposal_mode.py tests/test_corpus_scope_boundary.py tests/test_blueprint_proposal_live_protocol.py
```

## Options for the owner (not applied)

1. Make the golden fixtures independent of PDF producer bytes, for example by
   normalizing producer metadata in the synthetic PDF helper or choosing Observations by
   document name rather than hash order. Re-capture the goldens deliberately, as a
   reviewed change.
2. Or pin `pymupdf` for the test environment (a constraints file) and record the pin.
3. Install the `providers` extra in the test environment, or guard the two tests with
   `pytest.importorskip("ollama")`. Guarding would change the tests, so it needs owner
   approval under the campaign's "do not alter unrelated tests" rule.

There is no CI workflow in the repository (Phase 0, B-M). That is why the drift went unnoticed.
