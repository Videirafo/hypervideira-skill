# Capability Catalog

One master skill, with discoverable internal specialties. The catalog is derived from the current allowlisted master and module files and the existing routing vocabulary. It is not a remote marketplace, package manager or installation service.

    python hypervideira.py catalog
    python hypervideira.py catalog --search "jogo mobile"
    python hypervideira.py catalog --overlap

Each entry contains its public description, relative path, routing tags, toolkit version, MIT license declaration, conceptual provenance reference and SHA-256 digest. The digest identifies the UTF-8 instruction text normalized to LF, not a signed release or independently licensed component. Toolkit version is read from VERSION; individual module versions are not invented. Third-party references retain their own licenses and are not included as installed modules.

Search uses normalized whole-word matches in names, descriptions and existing tags, with deterministic ranking by match count and identifier. Search is advisory and does not replace the routing or mandatory security and quality policy. The overlap report compares whitespace-normalized bodies and shared routing tags. Shared tags are not semantic duplication; exact body matches require human investigation. No files are removed or modified.

Use the factory command to propose a new skill. Review its origin, license, purpose, distinct value and acceptance evidence before any registry change. No external catalog entries, network requests, credentials, private project records or automatic installation are supported. Keep the single root skill as the public activation point.
