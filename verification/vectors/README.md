# Verification Vector Catalogue

| Directory | Ownership | Generation/maintenance rule |
|---|---|---|
| `golden_vectors/` | Hand-authored canonical serializer reference images | Preserve reviewed expected-byte images; changes require independent byte-level review. |
| `negative_test_vectors/` | Malformed, out-of-range and mistyped serializer inputs | Keep each test's expected rejection contract explicit. |
| `protocol_test_vectors/` | PROT-001 through PROT-012 contract and transport-reference fixtures; PROT-013 uses the manifest in `verification/traceability/` | Maintain stable test IDs and traceability to the Verification Plan. |
| `generated_vectors/` | Deterministic M0.2 normalized-event corpus | Regenerate only with the associated versioned generator; verify using `--check`. |
| `reference_model_vectors/` | M0.3.3 semantic and M0.3.4 randomized book-state sequences | Keep expected results/snapshots frozen; use the matching versioned schema and runner. Regeneration is read-only under `--check`; `--write` requires reviewed intentional changes. |
| `../traceability/` | PROT/INV/REF requirement catalogues and JSON-defined INV corruption cases | Version the catalogues; use `traceability_catalog_v1.schema.json`; run TRACE to check paths, test methods, vectors, evidence and all 20 invariant cases. |

Generated normalized-event vectors are not substitutes for hand-calculated golden images or M0.3 order-book semantic/randomized sequences. See each directory's README and `docs/verification/verification_plan.md` for ownership and acceptance requirements.
