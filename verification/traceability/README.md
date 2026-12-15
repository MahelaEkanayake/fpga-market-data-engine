# Verification Traceability Data

This directory contains the machine-readable source data for the PROT, INV and REF verification identifier index. The catalogues are authoritative for identifier-to-implementation/test/vector/evidence mappings; the human-readable page at `docs/verification/verification_id_master_index.md` is generated from these files and checked by the TRACE suite.

## Files

| File | Contents | Identifier coverage |
|---|---|---|
| `protocol_requirements_v1.json` | Protocol requirement text, implementation paths, executable PROT tests, fixture references, suite IDs and host/hardware status | PROT-001 through PROT-013 |
| `invariant_cases_v1.json` | Requirement mapping plus one restricted, executable corruption scenario per invariant, including the expected complete violation-code set | INV-001 through INV-020 |
| `reference_requirements_v1.json` | Reference-model requirement text, concrete test methods/runners, shared SEM/RND vector selectors, any separate case-catalogue references and evidence | REF-001 through REF-015 |
| `verification_id_master_index_v1.json` | Namespace ranges, catalogue/schema locations, TRACE runner and PROT-013 manifest entry point | Master index |
| `prot013_schema_regression_manifest_v1.json` | Expected PROT/NT fixture inventory, event counts and the one documented Draft 2020-12 cross-property exception | PROT-013 |

## How the JSON is organized

These files are requirement catalogues and test-case definitions; they are not intended to create one event-vector file for every identifier.

- PROT entries point to the applicable protocol fixtures. PROT-013 points to a fixture-inventory manifest and the checked-in PROT/NT JSON fixture sets.
- Each INV entry contains a controlled corruption operation. TRACE supports only the operation names explicitly allowlisted in `verification/python/traceability/run_traceability.py`; fixture data cannot execute arbitrary Python.
- REF entries map requirements to directed Python tests and, where suitable, selectors in the shared SEM/RND event corpora. A requirement expressed by construction or a generated boundary sweep does not necessarily need a standalone event vector. REF-013 explicitly links to the INV JSON case catalogue.
- `python_status` describes the demonstrated host-side Python layer. `hardware_status` is separate and remains pending until the corresponding RTL/PL behaviour is implemented and verified.

## Change procedure

1. Update the relevant JSON catalogue or manifest and keep its schema-valid structure.
2. Add or update implementation/test/vector/evidence references in the same change.
3. If catalogue content changes, regenerate the human-readable index:

   ```bash
   python3 verification/python/traceability/render_master_index.py --write
   ```

4. Check the generated page and run TRACE:

   ```bash
   python3 verification/python/traceability/render_master_index.py --check
   python3 verification/python/traceability/run_traceability.py
   ```

5. Run the complete unified regression from a clean commit-bound source snapshot before committing refreshed acceptance evidence.

Do not mark an identifier `PASS` solely because its catalogue entry exists. The linked executable suite must pass, and host-side PASS must never be interpreted as hardware acceptance.
