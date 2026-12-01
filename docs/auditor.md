# Offline project auditor

Run from the HyperVideiraSkill directory:

    python3 scripts/audit.py /path/to/project
    python3 scripts/audit.py /path/to/project --max-entries 2000

JSON is written to standard output; no target files are created or modified. The default entry budget is 10,000. Source files up to 1 MiB are hashed to count byte-identical nonempty duplicates. Generated directories, symlink entries and common sensitive filenames are excluded. No source contents, paths, hashes, manifest values or credentials are printed. Run against a stable, trusted local checkout, not a hostile or concurrently modified tree; filesystem reads can update access times. These exclusions are best-effort, not a sandbox or a complete secret detector.

The six-point documentation/structure score counts README, license, security policy, agent guidance, test-directory and CI-directory presence. It is not an engineering maturity or security rating. Dependency analysis counts recognized manifests and lockfiles only; versions, licenses and vulnerabilities require separate review. Exact duplicates can be legitimate and are never removed. No dependency installation, build, test execution, network requests or automatic fixes. Truncation and read errors reduce coverage. Store redirected reports locally and review before sharing.
