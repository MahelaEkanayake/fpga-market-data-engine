# Repository Consistency Audit

**Repository:** `fpga-market-data-engine`
**Audit baseline:** uploaded revision `5296d20`
**Audit date:** 15 December 2026
**Scope:** Protocol and normalized-event contract, Python serializer/reference model, verification catalogues and evidence, architecture/interface specifications, Graphviz sources/renderings, Markdown navigation and repository hygiene.

## 1. Executive summary

The supplied audit report identified five high-severity, fifteen medium-severity and sixteen low-severity findings. The findings were independently checked against the uploaded repository rather than accepted solely from the report.

**Disposition:** 35 findings were corrected or explicitly reconciled. One medium-severity interface decision remains deliberately open: `IF-16` for the `SPREAD` register encoding. Its signedness, crossed-book representation and overflow policy were not guessed or silently frozen.

The six-operation normalized-event contract and its wire ABI were preserved. No RTL, Vivado, DMA or physical-board implementation is claimed by this host-side maintenance audit.

## 2. High-severity findings

| ID | Finding | Disposition |
|---|---|---|
| H-1 | Chained Graphviz edge attributes labelled every data-flow edge as AXI4-Lite | Corrected `02_data_flow.dot` to define the path edges separately and label only `status -> report`; SVG regenerated. |
| H-2 | MM2S/S2MM DDR data-flow arrows were inverted | Corrected `03_ps_pl_hardware.dot`: DDR/interconnect to DMA for MM2S reads, DMA to interconnect for optional S2MM writes; SVG regenerated. |
| H-3 | Serializer verification report described only six suites | Updated the current-run description to the eight-suite inventory. Historical M0.2 six-suite acceptance is explicitly identified as historical. |
| H-4 | M0.2 vector report presented its historical suite list as current evidence | Clarified that the six-suite table is M0.2-specific historical evidence and that the current runner has eight suites. |
| H-5 | REF-011 claimed unsupported-code coverage from RND | Removed RND and randomized-replay evidence from REF-011; unsupported normalized event codes remain mapped to the directed REF test. |

## 3. Medium-severity findings

| ID | Finding | Disposition |
|---|---|---|
| M-1 | Pipeline ordering differed between architecture documents | Aligned the hardware pipeline with lookup, dependency/hazard checking, ordered reservation and event preparation. |
| M-2 | Pool-conservation equations omitted in-flight RESERVED records | Added explicit FREE + RESERVED + ACTIVE equations for both order and price-level pools, with FREE + ACTIVE at quiescence. |
| M-3 | Snapshot bank membership conflicted with live status/error registers | Aligned interface, data-flow and snapshot diagram: progress/counters/occupancy/book summary are captured together; live `STATUS`, `ACTIVE_MODE` and sticky first-error context are read separately. |
| M-4 | First-error and last-error retention policies conflicted | Standardized on first fatal error retained until `ERROR_ACK`; later faults may increment counters but do not overwrite primary context. |
| M-5 | Initial DDR report-area reservation conflicted with optional S2MM scope | Removed any requirement to reserve a report area for the initial baseline; optional bulk S2MM remains separately approved future scope. |
| M-6 | PS/PL topology diagram had rank warning and incorrect topology | Corrected rank placement, made future status buffers explicitly optional and routed accelerator register access through the PS GP control path; Graphviz renders without warnings. |
| M-7 | Test-traceability diagram omitted TRACE | Added TRACE suite and arrow legend; regenerated SVG. |
| M-8 | Execution-price prose conflicted with the book-only ITCH mapping | Clarified that ITCH `E` carries Match Number but no execution-price field; normalized `execution_price`, Match Number and event flags remain reserved-zero. `EXECUTE` uses stored display price only for internal price-level updates. |
| M-9 | Status/interrupt names differed between architecture documents | Aligned operational status with the interface `STATUS` bits and aligned initialization/quiesce-drain/fault/progress interrupt names. Optional report IRQs are explicitly future-only. |
| M-10 | `SPREAD` signedness, crossed-book and overflow representation was unspecified | **Deferred intentionally as IF-16.** Register `0x1DC` remains provisional; IF-011 and VP-13 specify the tests required after the ABI decision. No encoding was invented. |
| M-11 | Verification Plan suite baseline and M0.3 milestone table were stale | Updated the current eight-suite baseline and M0.3.5/TRACE milestone description. Historical revision records remain historical. |
| M-12 | REF/INV suite and evidence mappings were asymmetric | Corrected the catalogue mappings: REF-011 no longer claims RND; REF-013 links the REF/SEM/RND/TRACE evidence it uses; REF-014 maps to REF/SEM; REF-015 maps to RND; INV entries include TRACE evidence. TRACE validates its own log destination without requiring its post-run output to exist before the process runs. |
| M-13 | Human REF matrix listed stale remaining work and semantic selectors | Removed completed randomized work from remaining-work descriptions, aligned REF-005/REF-007 semantic selectors with the catalogue and clarified REF-013/TRACE status. |
| M-14 | `INVALID_SIDE` error enum was unreachable; PROT-013 dependency failure escaped its BLOCKED path | Removed the unreachable enum/schema branch in favour of the existing width/range classification. Deferred PROT-013 manifest/dependency loading so a missing `jsonschema` dependency produces BLOCKED (exit 2) rather than import-time failure. |
| M-15 | Absolute interpreter paths leaked into logs; package `.git` statements conflicted | Sanitized the interpreter label and preserved inherited source provenance for child test runners. Clarified that the old package-snapshot run lacked `.git`, while the maintained release archive preserves `.git`. |

## 4. Low-severity and documentation/hygiene findings

| Finding group | Disposition |
|---|---|
| Hardware architecture ASCII fragment and control-path omission | Removed the malformed fragment and documented the separate PS GP paths to the accelerator AXI4-Lite slave and DMA AXI4-Lite control slave. |
| Heading hierarchy and duplicate headings | Corrected heading levels and renamed repeated hardware rationale/verification subheadings to be section-specific. |
| Version/date/reference drift | Updated current aligned document versions and current references; updated the Order Book Design date. Historical revision rows were not rewritten. The Verification Plan records the intentionally unpublished 0.13 revision gap rather than renumbering history. |
| Skipped identifiers | Added explicit tombstone notes for FR-26/FR-27, OI-06, OI-OB-11 and IF-09; identifiers are not reused. |
| Diagram detail drift | Corrected snapshot command labels, order-book hash/lookup depiction, control lifecycle transitions and legends; TRACE is present in the coverage diagram. |
| Reference-engine documentation and integer semantics | Corrected module responsibility wording; aligned serializer acceptance of `int`/`IntEnum` while explicitly rejecting `bool`. Added TRACE to the reference-engine documentation. |
| PROT-011 filenames and vector README | Normalized the 30 PROT-011 fixture names and updated the vector README to distinguish PROT-001..012 fixture directories from the PROT-013 traceability manifest. Updated the PROT-013 exception manifest to the renamed fixture. |
| Randomized replay generator wording | Clarified that normal regression regenerates the corpus in memory but does not invoke the generator's `--write` mode. |
| Timeout examples | Retained explicit per-command timeout overrides and the runner's own default; examples are not treated as conflicting runtime requirements. |
| Navigation/status wording | Expanded the documentation index with all verification guides and aligned M0.3.5/M0.3.6 wording. |
| Evidence provenance and historical commit subjects | Added/retained Git/source provenance in protocol evidence and serializer mappings for PROT-009/PROT-011. Historical commit subjects were not rewritten because commit history is immutable audit evidence. |

## 5. Verification performed

The following checks were run against the updated working tree before its clean commit-bound regression:

- Python compilation: `python3 -m compileall -q software verification/python`.
- M0.2 generator: byte-identical `generate_m02_vectors.py --check`.
- M0.3.4 generator: byte-identical `generate_randomized_replay.py --check`.
- Traceability index: `render_master_index.py --check`.
- Traceability execution: all 13 PROT identifiers mapped, all 20 INV corruption cases executed, all 15 REF identifiers mapped.
- Protocol runner: PROT-001 through PROT-013 passed after updating the renamed PROT-011 schema-exception path.
- JSON inventory and schema validation, Markdown local links, Graphviz rendering and SVG XML parsing.

Final clean commit-bound eight-suite results and their Git provenance are recorded in `verification/reports/evidence/m0_regression.log` after the source commit. The evidence is host-side Python verification only.

## 6. Explicitly open decisions and verification boundaries

1. **IF-16 / SPREAD:** the 32-bit register encoding remains open for unsigned/signed representation, crossed-book behaviour and full-range overflow policy. Do not consume `0x1DC` as a frozen software ABI until IF-16 is resolved and IF-011/VP-13 tests pass.
2. **Hardware implementation:** the register map and topology remain proposed until RTL/Vivado integration. No synthesis, timing closure, AXI transaction, DMA or board-level pass is claimed here.
3. **Optional future S2MM:** bulk status export is not part of the initial baseline and requires a separately approved interface definition.
4. **Historical records:** previous revision descriptions and Git commit subjects are retained as history; current baseline statements are updated separately.

---

This audit is a consistency and host-verification maintenance record. It does not replace the authoritative requirements, protocol, architecture or verification-plan documents.
