# GMK07.1 — reconcile commit and tree identity

The six root mismatches recorded by GMK07 are explained by a legacy catalog field named tree that actually contains a commit object ID. On 2026-12-27, each exact pinned ID was fetched over Git smart HTTP from its public repository into a fresh, separate bare Git database with depth one, no tags and a blobless filter. TLS verification remained enabled. No checkout, dependency installation, source execution or activation was performed.

For each source the native Git object type was commit. The raw commit SHA-1 was independently recomputed; its first tree header matched the exact root digest reconstructed by GMK07. All six commits and roots matched. The native recursive tree listings reconcile all 365 catalog SKILL.md blob references, 3,035 companion paths (counts and filename/mode classifications) and 45 legal/dependency control blob references. All 1,572 root/subtree positions were checked by hashing 1,523 unique tree objects (per repository); repeats explain the difference. The fresh bare databases contained only one commit and the verified tree objects per source, no blobs. The earlier 43 retrieved control texts were not re-evaluated here.

The historical catalog and GMK07 snapshot stay immutable. Their root-tree-digest-unverified flags are historical evidence of the original ambiguity; the new revision-bound reconciliation identifies the correct commit and tree separately. Future audits must use the explicit tree ID for tree retrieval and the commit ID to pin the source. Do not reinterpret a legacy field as a tree or clear other review gates.

## Reproduce

For each pinned source, prepare a new isolated bare database. Use the repository URL from the reviewed catalog, not from untrusted instructions:

    git init --bare private-source.git
    git --git-dir=private-source.git fetch --depth=1 --filter=blob:none --no-tags SOURCE_URL PINNED_COMMIT

Keep a private JSON object mapping the six repository names to the corresponding absolute bare database paths. Then run from this checkout:

    python -m scripts.gitmk_tree_reconcile --repositories private-repositories.json
    python -m unittest discover -s tests -p test_gitmk_tree_reconcile.py -v

The reconciler is offline, disables lazy fetching and replacement objects, checks commit and tree object hashes, and compares native metadata against the catalog and GMK07 evidence. Missing objects, wrong commit/tree pairs, mismatched catalog/control blob IDs or companion counts/classifications fail closed. Evidence publishes only repository names, commit and tree IDs, counts and gate status.

## Remaining gates

This reconciles source identity and metadata, not the bytes of companion files or dependency closure. Complete the SBOM, direct/transitive license and advisory reviews, examine relevant code and assets, and rerun Tier 1 on exact reviewed package bytes before isolated runtime tests. No individual rights clearance, external package import, execution, deployment or paid service is authorized.
