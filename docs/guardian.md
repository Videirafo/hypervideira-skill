# Guardian
Run python hypervideira.py guardian /path/to/project --strict on a stable authorized checkout. Reports count rule signals without printing paths, source or credential values. P1 includes possible credentials and dangerous YAML settings; P2 includes review indicators. NO-GO blocks even without strict mode; strict also blocks REVIEW. Use --fingerprint and --expected only for a trusted baseline of the same selected-file scope. This is not a complete inventory or a signature. No baseline is emitted when coverage errors, links, special files or sensitive names are detected. The tool skips generated directories, selected private filenames, unsupported formats and large files. It checks basic POSIX mode bits, not Windows ACLs, cloud permissions, dependency advisories or actual agent resistance to hostile instructions. It never executes target code, modifies files or sends network requests. Reads may update access times. Use only stable trusted directories; this is not an adversarial filesystem sandbox. False positives and false negatives are possible.

## Private finding review annotations (2.0.1)

The optional --reviews argument reads a JSON file outside the scanned directory. Copy templates/finding-review.json into a private location. Each record requires path (exact relative POSIX-style path), rule (one supported text or mode rule), sha256 (full current file digest), reviewer (declared identity), reason (documented rationale), and expires (UTC date, at most 90 days ahead). No globs, duplicate records or automatic discovery. Do not include matched values or confidential text. Reviewer identities are not authenticated.

Annotations are triage evidence only: they do not remove findings, bypass strict mode, permit a release, or prove that a finding is a false positive. The report exposes only matched and unmatched counts, not paths, hashes or reasons. An expired or invalid annotation file is refused. An unmatched annotation blocks readiness. Changed file bytes invalidate the record. Sensitive filenames that the scanner deliberately skips cannot be annotated by this mechanism; record their review separately without opening confidential values. The scanner also covers mjs, cjs, mts and cts text files.

## Evidence-based triage

Schema 2 review files extend each schema 1 record with two required fields: classification and evidence. Allowed classifications are synthetic_fixture (only for potential_secret), false_positive, confirmed_issue and needs_investigation. Evidence is a short sanitized description of actual investigation or test results, not secret content. Schema 1 remains supported and is reported as reviewed_unspecified.

The triage summary counts file-rule pairs, declared classifications, unreviewed pairs, unreviewed high-priority pairs and sensitive filenames deliberately left unread. A matched classification is valid only for the same file bytes and rule within its expiry. It is a reviewer declaration, not independent proof. A test filename, placeholder string or claim alone is not enough to classify a finding.

Every original finding and priority remains unchanged. A classification cannot clear strict mode, permit publication or suppress any signal; even a classified fixture remains subject to the existing gate. Investigate confirmed issues and unknown signals separately. Never test a suspected credential against a live provider without authorization.

Conceptual reference: GitHub Docs, About secret scanning alerts and Resolving alerts from secret scanning. This toolkit implements its own advisory classifications, not GitHub alert dismissal or bypass.

## Verificação complementar do Git

Execute `python scripts/git_security_gate.py . --staged` antes do commit. O CI verifica a árvore HEAD; `python scripts/git_security_gate.py . --history` verifica sinais em commits de um clone com histórico completo. O resultado não é uma certificação: apenas assinaturas conhecidas e nomes de arquivos são verificados. Não publique credenciais, não suprima achados automaticamente e faça rotação imediata de chaves expostas. Use um scanner especializado adicional para a auditoria integral.
