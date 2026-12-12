# Synthetic document and wire fixtures

All files are generated locally by `generate.py` from synthetic text and geometry. They contain no copied manufacturer PDF, keys or customer data. Rebuild with `python tests/fixtures/documents/generate.py` after installing the `documents` extra.

- `native.pdf` and `two-pages.pdf` contain a selectable text layer using a small generated PDF and a standard Helvetica resource.
- `scan.png` and `scan.pdf` contain a rasterized version of the parser test table. OCR may confuse zero with O; tests do not silently repair part numbers.
- `wire`, `broken`, `tee`, `cross` and `dot` images isolate wire-topology rules.
- `labeled.png` and `schematic.pdf` use explicit `U1.3` / `U2.1` pin tags. They test real OCR, PDF rendering and reviewable net proposals.
- `oversized-page.pdf` and `too-many-pages.pdf` exercise resource limits with valid PDF structure.

Real Tesseract tests run when the executable is installed; the dedicated CI job installs it explicitly. Native PDF and geometry tests use the optional Python dependencies. Missing-engine, timeout, source-page, ambiguous-label and explicit-review behavior are also tested without marketplace or LLM calls.
