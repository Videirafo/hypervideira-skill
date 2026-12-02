# Portable command interface

Portable entry point, no installation into system directories, package registry or privileged service. Clone the repository, open the folder in VS Code, and use Python 3.10+.

    python hypervideira.py --help
    python hypervideira.py doctor
    python hypervideira.py validate
    python hypervideira.py route "jogo mobile"
    python hypervideira.py plan --task "jogo mobile"
    python hypervideira.py audit /path/to/project
    python hypervideira.py qa examples/qa-example.json
    python hypervideira.py memory --help
    python hypervideira.py guardian . --strict
    python hypervideira.py context --task "jogo mobile" --summary
    python hypervideira.py adapter --list
    python hypervideira.py research --help
    python hypervideira.py checkpoint --help
    python hypervideira.py council --help
    python hypervideira.py learning --help
    python hypervideira.py recovery --help
    python hypervideira.py factory --help
    python hypervideira.py catalog --overlap
    python hypervideira.py performance --case mobile --samples 5
    python hypervideira.py release-check
    python hypervideira.py creative-validate examples/creative-project.json

The CLI delegates to fixed local modules. It does not run arbitrary commands or grant permissions. On Linux use python3 if python is unavailable; on Windows use py -3 if necessary. No installer, registry entries or PATH changes are needed. To stop using it, remove the cloned folder after verifying it contains no local work; the separate knowledge database is retained and should be managed independently.

Guardian is integrated. The consolidated release requires revision-matched evidence and human review. CI checks Linux and Windows hosted runners; this is not certification of all supported devices or client applications. Symbolic-link tests may skip on hosts without the necessary privilege. Doctor reports repository hygiene separately from release readiness.
