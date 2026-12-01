# Adaptive harness

The context planner assembles an advisory bundle of existing public instructions, selected by task. No agent process, hook, model call, network request or private memory lookup is started. No task text is returned in the report.

    python hypervideira.py context --task "mobile game" --profile standard --summary

Profiles:
- minimal: up to 12000 characters and two optional modules.
- standard: up to 18000 characters and six optional modules.
- deep: up to 26000 characters and fifteen optional modules, including additional review guidance.

A character budget applies to instruction_bundle only, not to the JSON wrapper or the client context window. It is not a tokenizer or a measured cost estimate. Mandatory guidance cannot be truncated. If it does not fit, the planner returns NO-GO. Omitted optional modules are explicit and require review. Without --summary the output includes the selected public guidance. Never paste confidential task text into a command history.

The six advisory roles describe sequential review responsibilities; they are not independently running agents. To use a native client, read the client instructions and manually supply the selected public guidance. Client permissions remain authoritative. No runtime hook or client configuration is installed.

Design inspiration: selective context, specialized roles and cross-client portability described in the ECC project. This implementation is independently written and does not bundle ECC code, hooks, manifests or external services.
The master skill is now self-contained; the larger character ceilings accommodate its unified capability map. Optional modules remain bounded. No token savings are claimed without measurement.
