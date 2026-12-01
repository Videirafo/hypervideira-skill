# Reviewed learning

Use the existing local Intelligence database. Lessons, solutions and decisions are candidates by default, never trusted instructions. The new command lists candidate identifiers, records an explicit review, and recalls only currently approved content.

    python hypervideira.py learning --db /private/path/notes.sqlite3 --project demo candidates
    python hypervideira.py learning --db /private/path/notes.sqlite3 --project demo review --id RECORD_ID --decision approved
    python hypervideira.py learning --db /private/path/notes.sqlite3 --project demo recall --id RECORD_ID --include-body

Supply a short sanitized review rationale through standard input. Use decision rejected to revoke an earlier approval. Each review is a quality record with a reserved title; the latest review is bound to the candidate's exact content digest and project. No schema migration is required. A malformed or stale review blocks recall. Candidate titles and bodies are hidden by default. Generic privacy and instruction checks also run before approval and recall. Review all notes manually.

These are operator-managed advisory records, not authenticated approvals or access control. Anyone with database write access can alter records or forge a review; do not treat this as a tamper-resistant audit log. SQLite remains unencrypted. The existing memory search remains unchanged and does not filter for approval. Keep the database outside Git, use separate databases across trust domains, and never store confidential content or operational credentials. No automatic collection, model training, execution, cross-project transfer, synchronization or publication occurs.
