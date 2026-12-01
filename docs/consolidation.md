# Consolidation candidate

Portable entry point, no installation into system directories, package registry or privileged service. Clone the repository, open the folder in VS Code, and use Python 3.10+.

    python hypervideira.py --help
    python hypervideira.py doctor
    python hypervideira.py validate
    python hypervideira.py route "jogo mobile"
    python hypervideira.py plan --task "jogo mobile"
    python hypervideira.py audit /path/to/project
    python hypervideira.py qa examples/qa-example.json
    python hypervideira.py memory --help

The CLI delegates to fixed local modules. It does not run arbitrary commands or grant permissions. On Linux use python3 if python is unavailable; on Windows use py -3 if necessary. No installer, registry entries or PATH changes are needed. To stop using it, remove the cloned folder after verifying it contains no local work; the separate knowledge database is retained and should be managed independently.

Release readiness remains pending: Guardian is not integrated, the official VERSION stays at 1.2.0, and the combined release requires review. CI checks Linux and Windows hosted runners; this is not certification of all supported devices or client applications. Symbolic-link tests may skip on hosts without the necessary privilege. Doctor reports repository hygiene separately from release readiness.
