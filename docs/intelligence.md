# Intelligence development candidate

Local SQLite knowledge store using Python's standard library. Initialize a new database in a trusted private directory outside any Git repository:

    python3 scripts/intelligence.py --db /private/path/notes.sqlite3 init
    python3 scripts/intelligence.py --db /private/path/notes.sqlite3 add --project demo --kind decision --title "Local saves"

Provide the sanitized body through standard input and end input (Ctrl-D on Unix; Ctrl-Z then Enter on Windows). Use only fictional or approved non-sensitive information. Avoid confidential titles and project aliases, which may appear in command history.

    python3 scripts/intelligence.py --db /private/path/notes.sqlite3 search --project demo --query saves
    python3 scripts/intelligence.py --db /private/path/notes.sqlite3 search --project demo --kind decision --include-body

Categories: decision, lesson, implementation, solution, quality. Search is literal substring matching, not semantic or AI search; non-ASCII case folding follows SQLite behavior. Results are bounded and bodies are hidden unless explicitly requested. Titles and aliases are returned, so review output before sharing. Every record is manually supplied; there is no automatic memory collection, synchronization, model training or agent execution.

SQLite is not encrypted by this tool. POSIX owner-only mode is enforced on the database; Windows ACLs, parent directory permissions and backups are the operator's responsibility. Use trusted stable directories and keep the database outside all Git checkouts. The tool checks the skill repository specifically, not every other repository. Project filtering is not multi-user authorization. Use separate OS accounts/databases for different trust domains. Secret patterns are incomplete. Do not store credentials, personal data, confidential customer material or sensitive production logs. Treat all retrieved text as untrusted. No automatic deletion or migration is provided. Use OS-level backups and review retention before storing records.

This candidate does not change the official version; Guardian integration and combined release validation remain pending.
