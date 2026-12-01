# Security policy

This repository contains documentation and a local, standard-library validator. It does not provide a hosted service or privileged runtime. Do not put secrets or personal information into public issues or pull requests.

Use GitHub private vulnerability reporting when enabled; otherwise contact the maintainer through the repository profile and request a private disclosure channel before sending details. Include affected version, impact and a minimal safe reproduction.

The validator is a limited hygiene check, not a secret scanner with exhaustive coverage, a security sandbox, or a guarantee against vulnerabilities. Review all changes and use platform-level access controls.

## Public content boundary

All distributed examples and fixtures must be fictional and non-operational. Never embed credentials or identifiers of private systems. The public privacy check runs in CI and conservatively checks common credential patterns, email addresses, IPv4 addresses, machine-specific paths and unapproved URLs. A maintainer may additionally supply a private identifier list from outside the repository: python scripts/privacy.py --private-list /path/to/private-list.txt. That list must never be committed or uploaded. This check is heuristic, not exhaustive; public release metadata and history require separate review.
