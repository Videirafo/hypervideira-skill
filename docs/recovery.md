# Context Recovery

Carry forward an explicit, sanitized handoff snapshot, not a transcript or an automatic memory dump. Copy templates/handoff.json to a private location outside Git. Record the project alias, exact reviewed commit, objective, decisions, completed work with evidence, unresolved items, constraints and one next action.

    python hypervideira.py recovery --snapshot handoff.json --project demo --revision FULL_GIT_COMMIT_SHA

The default output contains counts and a content digest, not original notes. Add --include-body only after verifying the scope and deciding that the recipient may see the sanitized text. The expected project and revision must be established independently; changing a snapshot label does not revalidate its evidence. Known privacy and suspicious instruction patterns block recovery. The digest is not a signature. Use the existing checkpoint and QA commands to verify actual gates.

This command validates an explicitly supplied local snapshot. It does not read past conversations, discover projects, sync storage, import memory, authenticate evidence or execute the next action. No cross-project transfer is automatic. Keep the actual snapshot outside public repositories and protect local access. Do not include confidential information even when working locally. The generic heuristics cannot detect all sensitive content.
