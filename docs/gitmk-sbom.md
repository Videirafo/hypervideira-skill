# GMK07.2 — dependency and license observation

On 2026-12-28 the 45 controls from GMK07 were retrieved by pinned blob ID, including both previously oversized lockfiles. All Git blob hashes and the available historical SHA-256 digests matched. No dependencies, third-party packages or external scripts were installed or executed.

The inventory covers four npm locks, one uv lock and one pnpm v9 lock: 1,637 package occurrences, 1,406 unique exact registry package identities. It also records 161 manifest declaration entries, source scope, integrity-field presence, 20 legal text observations and 19 manifests (three build/control formats not parsed). The pnpm reader inventories the strict packages section, not its dependency graph. Direct-name matches are heuristic, including platform/optional variants; other occurrences may be transitive or belong to another scope. One local uv package is excluded from registry-component counts. Unlocked manifests and external requirements remain unresolved. No hash field is proof that a distributable package was downloaded or verified.

OSV querybatch returned responses for all 1,406 exact identities in 19 batches; 21 components had matching advisory IDs (49 distinct IDs). These are reported matches, not severity or exploitability determinations. No-match results only describe the observed responses, not absence of vulnerabilities. Record query and response SHA-256 hashes. Recheck at every release.

There were 318 components with license declarations in the npm locks; official npm/PyPI metadata was checked for 88 direct-name candidates missing lock declarations. All 88 exact identities returned metadata and 85 returned a bounded license declaration, including one reference to a separate license file. 1,004 components lack a substantive license declaration after these observations, and 40 carry reciprocal-license review signals. No legal permission, license compatibility, artifact license text or package integrity is certified; all components require review.

## 2026-12-30 correction — uv optional and development groups

The original 2026-12-28 observations above are retained for historical comparison, not current coverage. Re-reading the pinned uv lock (Git and SHA-256 verified) identified 31 rather than 15 direct-name matches: 16 additional optional/development packages. The parser now includes both group maps for local projects, normalizes Python names, and rejects invalid group structures. Exact component identities and the 19 previously observed OSV batches did not change; no new advisory query is claimed.

The corrected inventory records 104 registry targets, 98 observed metadata responses (10 new), 94 bounded license declarations (9 new), and six unavailable added results. 995 components still lack a substantive license declaration and 41 carry reciprocal-license review signals. The new targets and correction provenance are recorded in the JSON, including the SHA-256 of the previous snapshot. Unavailable results do not establish license absence or permission. No external dependency was installed or executed.

## Reproduce

Prepare a private directory with each reviewed control blob named by its Git object ID and a .blob extension; source IDs and paths are in the GMK07 evidence, and resolved tree IDs in GMK07.1. Keep raw texts and registry responses private.

    python -m scripts.gitmk_sbom --blobs private-blobs
    python -m scripts.gitmk_sbom_lookup private-inventory.json

The optional lookup command performs public read-only OSV and registry metadata queries; save its two arrays (osv and registry) in separate private JSON files. No API tokens, packages or paid services are required. Failed or incomplete lookups remain unverified. Then:

    python -m scripts.gitmk_sbom --blobs private-blobs --osv-observations private-osv.json --registry-observations private-registry.json
    python -m scripts.gitmk_sbom --blobs private-blobs --cyclonedx
    python -m unittest discover -s tests -p test_gitmk_sbom.py -v

The CycloneDX component export identifies its composition as incomplete; it does not claim graph completeness or schema-validator certification. The public JSON is a reviewable inventory with exact identities after decoding. Public package separators and four-part version literals are represented using standard JSON Unicode escapes to avoid address-pattern false positives, without disabling any privacy checks.

## Decision

Do not import or activate any external skill on this inventory. Prioritize advisory triage and actual licenses, complete dependency resolution and individual file rights, and review code/asset contents. Then stage only explicitly authorized candidates and run SkillEvaluator on exact package bytes. Production and existing implementations remain untouched.
