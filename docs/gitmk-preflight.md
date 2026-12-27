# GitMK public-source preflight — 2026-12-26

The JSON snapshot records public repository/path identifiers and hashes only; external instruction bodies and raw licenses are not redistributed. Sample selection: all 55 cataloged skills from five smaller collections plus 20 MengTo skills selected for mobile games, animation, graphics, performance and testing. 290 catalog entries remain unexamined at this stage.

Observed results: 75/75 obtained directly by GitHub blob ID and matched both byte length and Git object SHA-1; SHA-256 calculated independently. Basic frontmatter and path name matched on all 75; no equal SHA-256 in this sample. Root license files for all six collections were retrieved at the catalog tree ID; Git blob IDs and basic MIT/Apache license text markers matched. This is not file-level rights approval; review nested licenses, notices, dependencies and commercial terms before reuse.

The heuristic signals are leads, not proven vulnerabilities; ordinary documentation and safe guardrails may trigger them. They neither implement a comprehensive secret scan nor prove absence of unsafe content. In particular there are external write/spending signals, credential-related terms, companion references and one instruction-override text signal. Do not execute these instructions, install their packages, or grant tools on that basis.

For an authorized private input file containing the fetched skill observations (repo, path, content) and root license observations (repo, tree, path, blob, content):

    python -m scripts.gitmk_preflight private-observations.json
    python -m unittest discover -s tests -p test_gitmk_preflight.py -v

The tool does not fetch, install, execute or write third-party files; it outputs only a metadata report. Keep input files outside the checkout and protect or remove temporary data according to local policy. The checked-in snapshot is evidence of a dated static observation of public sources, not a runtime validation or an approved integration. Tests verify the reporting logic, not the truth of every upstream claim.

Next: inspect referenced companion files and dependency closure, compare capabilities with native and AgentOS implementations, perform individual rights and security review, then run SkillEvaluator Tier 1 against a complete isolated review package. No Tier 1 or runtime result, semantic overlap decision, production change or activation in this stage.
