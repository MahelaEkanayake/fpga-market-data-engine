# Repository Audit and Corrective Update — 14 December 2026

## Audit input

- Uploaded source archive: `fpga-market-data-engine-main.zip`
- Uploaded archive SHA-256: `ea2b46360bbe21f22f90cb2b249f43ce02a3fd2f8748ca53b2fcf095719e8f13`
- Archive integrity: PASS
- Files in the source tree: 204
- `.git` directory in the archive: absent (the upload is a source snapshot, not a Git clone)

## Findings

### A-01 — M0.3 status contradiction (documentation)

The Verification Plan's M0.3 acceptance subsection stated that M0.3.1 through M0.3.6 were completed, while Section 4.2.2 correctly marked M0.3.6 as partially implemented and listed versioned semantic JSON vectors and deterministic randomized replay as outstanding.

**Correction:** the acceptance subsection now states that M0.3.1–M0.3.5 are implemented or covered at the documented model boundary, while M0.3.6 remains partial. The remaining M0.3.6 deliverables are explicitly retained as open work.

### A-02 — M0.2 evidence provenance differs between supplied artifacts

The uploaded archive's `m0_regression.log` records:

- Git HEAD: `f525504b36b9bea53da071a2b7281d8737fe555e`
- Source/design/vector manifest SHA-256: `d3859f5ffe703d7a9e4f41f608326f64ddb1cac6f2b50e541f67f69e0aa52959`
- Combined-log SHA-256: `eb95572cc9c3b6ebe0e424114e1736b6673d473994557e96342ffdd43f8e0e87`
- Working tree before run: clean

The separately supplied local terminal transcript records a different run:

- Git HEAD: `d5fa84f`
- Source/design/vector manifest SHA-256: `f4d12b970c8c89102afd09ab05f05295bcfb9bd7a3ecdb22f17475bbcb8ae50c`
- Combined-log SHA-256: `72014a184ecbd48e7edba5165eca3f3332f509509761a5746edb207266783200`

These are not the same execution record. The archive itself contains no `.git` metadata, so the audited snapshot cannot independently establish which commit is the exact current `main` revision or prove the relationship between the two Git trees.

**Correction:** M0.2 remains implementation-complete but acceptance/provenance reconciliation remains open. The apply guide requires a fresh clean-tree run from the user's actual current `main` checkout and a separate evidence commit. No commit identity is fabricated in this package.

### A-03 — M0.2 generator terminology overstated stateful validity

The M0.2 corpus is built from standalone normalized-event objects and validates fixed-width fields, event-specific profile constraints, schema, canonical serialization and reserved fields. It does not replay an evolving order book. Consequently, it cannot establish state-dependent preconditions such as whether an EXECUTE references an active order or whether its quantity is within the order's remaining quantity.

**Correction:** documentation now calls these records *normalized-event-profile-valid*. Stateful book-transition validity and expected post-event book state are explicitly assigned to M0.3.

### A-04 — Generator verification omitted identity and sequence assertions

The generator deliberately creates unique test IDs and strictly increasing source feed sequence values with possible gaps, but the original GEN checker did not assert those two properties or directly exercise invalid argument types at the public builder boundary.

**Correction:** GEN now checks 60/60 unique test IDs, strictly increasing feed sequence values and the presence of non-contiguous gaps. The generator validates event type, index and seed types/ranges, and GEN checks six invalid-argument cases.

### A-05 — Routine command ordering could rewrite a corpus after checking it

The dashboard placed `--check` before `--write` in the routine verification snippet, which could modify the checked-in vector after the read-only verification step.

**Correction:** routine instructions now run `--check` and the GEN/full regression only. The `--write` command is documented separately for intentional reviewed regeneration, followed by a read-only re-check.

### A-06 — Markdown whitespace errors

The prior M0.2 report and README included trailing whitespace that `git diff --check` reports, including lines reported during the user's commit attempt.

**Correction:** trailing whitespace was removed from the files touched by this audit. The supplied validation guide runs `git diff --check` before committing.

### A-07 — Architecture and requirements pages referenced an outdated verification-plan version

Several architecture and requirements pages still referenced an older Verification Plan revision after the plan had advanced to v0.13.

**Correction:** all cross-references in the architecture and system-requirements Markdown documents now point to v0.13. A repository-wide search found no remaining outdated verification-plan version references.

## Validation

The source snapshot was compiled and its pre-correction five-suite regression (GV, GEN, NT, PROT and REF) passed in an isolated extraction. After the corrections, the GEN suite was extended and its generated corpus was regenerated from the updated generator source.

The corrected package's full regression is run again during package validation. Because this archive does not contain `.git`, that package-extraction run will record Git provenance as unavailable. The authoritative clean commit-bound run must be repeated after applying the package in the user's real Git checkout.

## Acceptance boundary

- M0.1 remains accepted at the host-side specification/Python contract level.
- M0.2 implementation is complete; final acceptance awaits clean `main` provenance reconciliation.
- M0.3 remains open. M0.3.6 semantic JSON vectors, complete `REF-001`–`REF-015` mapping and deterministic randomized replay are not included in this correction package.
- No RTL, AXI DMA, synthesis, timing-closure or physical Arty Z7-20 verification is claimed.

## Post-correction package validation

The corrected source snapshot was validated after applying the findings above:

- Python source compilation: PASS.
- Deterministic corpus `--check`: PASS.
- GEN: PASS — 60 records, 60 unique IDs, strictly increasing source sequence with 54 non-contiguous gaps, 6/6 generator argument guards, 12/12 field offsets, 48/48 malformed type/range rejections, 12/12 missing-field rejections, three reserved-zero checks, timestamp boundary and padding mutation.
- NT: 7/7 PASS.
- PROT: 13/13 PASS, including 96 PROT-013 schema-checked instances and 7/7 targeted NT schema failures.
- GV: 7/7 PASS.
- REF: 57/57 PASS.
- Unified regression: all five active suites PASS.
- JSON files parsed: 81.
- SVG files parsed: 18.
- Graphviz DOT source render checks: 18/18 PASS.
- Relative Markdown links checked: 71; missing targets: 0.
- Trailing whitespace in repository text sources: 0.
- Outdated Verification Plan cross-references remaining: 0.

The final unified run was performed at `2026-12-14T09:38:23Z` in the extracted source snapshot using Python 3.13.5. It recorded source/design/vector manifest SHA-256 `5c9d30f4f7339595ddc920729d74864f15b178642a9b7edeae21e151b29b91c9` and combined-log SHA-256 `43740002d25def9cafae29bcb923bdf2759bdaa505ab53add827213b69676efe`. Git provenance was unavailable because this validation extraction deliberately had no `.git` directory. This run validates the package contents; it does not replace the required clean commit-bound run in the user's local repository.
