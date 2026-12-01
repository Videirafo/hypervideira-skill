# Skill Factory

Create a reviewed skill proposal from a structured specification. Copy templates/skill-spec.json outside the repository and fill in a new generic lowercase name, description, use cases, workflow steps, acceptance criteria, exclusions and existing toolkit modules. Security and quality are always included. Existing core module names cannot be reused.

    python hypervideira.py factory --spec skill-spec.json
    python hypervideira.py factory --spec skill-spec.json --format markdown

The JSON preview contains the suggested relative path, public instruction text and its SHA-256 digest. Markdown output is for manual review only. The command does not create or install files, register modules, execute acceptance checks, generate executable code, or publish content. It does not invent a specification from a vague objective. Acceptance checks describe what must be tested; they are not test results.

Use fictional examples, no operational identifiers or private data. The existing privacy and Guardian heuristics inspect the proposal. A maintainer may additionally pass --private-list with a private identifier list stored outside the repository. The generic checks are not exhaustive and the list is not included in output. A failed preview emits fixed reason codes and no proposal content.

Before adopting a skill, review the scope and originality, compare with existing skills, verify actual acceptance evidence, update the relevant registry and allowlist through a reviewed change, and rerun the quality and privacy gates. Native client loading and instruction compliance require separate testing. No external service, AI call or automatic installation is involved.
For comparative evaluation of proposed improvements, use the [Capability Fitness](fitness.md) guide and add focused regression cases before adoption.
