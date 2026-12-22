# Client compatibility

This repository is a portable Markdown playbook, not a plug-in, installed skill registry or MCP service. No API keys, network connection or privileged installation are necessary for the local scripts.

- Codex: open the cloned folder and explicitly request reading AGENTS.md and the root SKILL.md.
- Claude Code: open the folder and explicitly request reading the same files.
- Cursor: open the folder and request reading those files in agent chat.
- VS Code: open the folder and reference the files in the coding assistant of your choice.

These are manual workflows; native skill discovery and client-specific installations have not been verified. Do not overwrite existing project instructions. Review local tool permissions and use the routing command to select relevant modules.

## Client instruction previews

The adapter command creates a reviewed instruction preview from the adaptive context engine and emits JSON or UTF-8 Markdown to standard output. It reads only the toolkit's known instruction files, not destination repositories, task history or private memory.

    python hypervideira.py adapter --list
    python hypervideira.py adapter --client codex --task "mobile game"
    python hypervideira.py adapter --client cursor --task "mobile game" --format markdown

| Client | Suggested project path |
| --- | --- |
| Codex | AGENTS.md |
| Claude Code | CLAUDE.md |
| Cursor | .cursor/rules/hypervideira.mdc |
| OpenCode | AGENTS.md |
| VS Code with GitHub Copilot | .github/copilot-instructions.md |
| Generic chat | Paste reviewed text manually |

The formats are based on the respective public client instruction documentation. Cursor preview uses manual-reference rules with alwaysApply set to false. For a single task, prefer supplying the preview directly rather than persisting it as project-wide guidance. Never replace existing instructions blindly or install multiple redundant variants. The adapter does not create files or update client configuration. Inspect the preview and manually merge only appropriate instructions into a project when authorized. The digest covers the UTF-8 content; it is an integrity indicator, not a signature.

Missing required context, omitted routed modules or public privacy signals block export. The character budget applies to the original bundle only; the client header and advisory role descriptions are additional. Native client loading and instruction compliance are not tested by this toolkit. No subscription, API usage, agent runtime or third-party service is included.

## Compatibility matrix 3.7
The plugin selector provides review-only profiles for ten agents: ChatGPT, Codex, Claude Code, Copilot, Cursor, OpenCode, Gemini CLI, Hermes, OpenClaw and Pi. Run `python plugins/hypervideiraskill/tools/skill_selector.py --matrix` or add `--agent codex` to a skill selection. Existing adapter previews and revision-bound agent-catalog evidence remain the qualification mechanisms. No native runtime is certified by a local profile.
