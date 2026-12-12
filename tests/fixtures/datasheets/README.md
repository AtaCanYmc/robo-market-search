# Datasheet parser fixture

`hc00-text.txt` is a small synthetic table layout for offline extraction tests. Pin numbers and the recommended supply range correspond to the SOIC/TSSOP variants in [TI SN74HC00, SCLS181H](https://www.ti.com/lit/ds/symlink/sn74hc00.pdf). Other rows and ordering are test scaffolding, not a copied full datasheet or a design specification. The test intentionally puts a different range in an absolute-maximum section to prove section isolation.

Production callers supply authentic extracted text themselves. Fixtures cover line provenance, missing sections, conflicting values, malformed pins and unsupported layouts. The extractor does not download URLs, perform OCR, or infer connections from schematic images.
