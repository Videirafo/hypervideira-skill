"""Team workflow, private checkpoint persistence and evidence-gated route proposals."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess

from . import agent_catalog, intelligence, recovery
from .research import read_report
from .validate import ROOT
from plugins.hypervideiraskill.tools import team_workflow
from plugins.hypervideiraskill.tools.model_policy import eligible_routes

def _canonical(snapshot):
    return json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

def _review(snapshot, project, revision):
    result = recovery.recover(snapshot, project, revision)
    if result["decision"] != "READY_FOR_HUMAN_REVIEW":
        raise ValueError("Checkpoint review failed")
    body = _canonical(snapshot)
    if len(body) > intelligence.MAX_TEXT:
        raise ValueError("Checkpoint too large")
    key = hashlib.sha256(("team-checkpoint:" + body).encode("utf-8")).hexdigest()[:32]
    return result, body, key

def save_checkpoint(db_path, snapshot, project, revision):
    result, body, key = _review(snapshot, project, revision)
    title = "team-checkpoint:" + revision
    with intelligence.connect(db_path) as db:
        db.execute("INSERT OR IGNORE INTO records VALUES (?, ?, ?, ?, ?, ?)",
                   (key, project, "implementation", title, body, datetime.now(timezone.utc).isoformat()))
        row = db.execute("SELECT project,kind,title,body FROM records WHERE id=?", (key,)).fetchone()
        if tuple(row) != (project, "implementation", title, body):
            raise ValueError("Checkpoint identity collision")
    return {"id": key, "sha256": result["sha256"], "decision": "SAVED_FOR_REVIEW",
            "automatic_execution": False, "authority_granted": False}

def resume_checkpoint(db_path, project, revision, include_body=False):
    intelligence.project_id(project)
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Invalid revision")
    with intelligence.connect(db_path, read_only=True) as db:
        row = db.execute("""SELECT id,body FROM records WHERE project=? AND kind='implementation'
                            AND title=? ORDER BY created_at DESC,id DESC LIMIT 1""",
                         (project, "team-checkpoint:" + revision)).fetchone()
    if row is None:
        return {"decision": "NO_CHECKPOINT", "automatic_execution": False, "authority_granted": False}
    snapshot = json.loads(row["body"])
    result, body, key = _review(snapshot, project, revision)
    if key != row["id"] or body != row["body"]:
        raise ValueError("Checkpoint integrity mismatch")
    if include_body:
        result["snapshot"] = snapshot
    return {**result, "id": key, "authority_granted": False}

def propose_routes(workflow, audit, evidence, policy, classification, budget, *,
                   partial=False, side_effect=False, root=ROOT):
    """Candidates only. Audit data and policy must be supplied by a trusted operator."""
    planned = team_workflow.plan(workflow)
    blocked = {"decision": "NO_GO", "candidates": [], "external_actions": False,
               "automatic_execution": False, "authorization_granted": False,
               "fallback_allowed": False}
    if type(partial) is not bool or type(side_effect) is not bool or partial or side_effect:
        return {**blocked, "reason": "uncertain_or_partial_effect"}
    if audit is None or not isinstance(evidence, dict) or not isinstance(policy, list):
        return {**blocked, "reason": "missing_reviewed_evidence"}
    if not all(isinstance(row, dict) and isinstance(row.get("name"), str) for row in policy):
        raise ValueError("Invalid route policy")
    names = [row["name"] for row in policy]
    if len(names) != len(set(names)) or any(name not in agent_catalog.AGENTS for name in names):
        raise ValueError("Duplicate or unknown agent")
    permitted = eligible_routes(policy, classification, budget, required=planned["skills"])
    if not permitted:
        return {**blocked, "reason": "policy_denied"}
    reviewed = agent_catalog.catalog(root, evidence, audit)
    required = set(planned["skills"])
    candidates = [name for name in permitted if required <= {entry["name"] for entry in reviewed[name]["available"]}]
    if not candidates:
        return {**blocked, "reason": "no_revision_verified_route"}
    return {**blocked, "decision": "REVIEW_ONLY", "candidates": candidates[:3],
            "fallback_allowed": len(candidates) > 1,
            "reason": "operator_review_required_before_each_attempt"}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    plan = sub.add_parser("plan")
    plan.add_argument("--workflow", choices=tuple(team_workflow.WORKFLOWS), required=True)
    plan.add_argument("--agent")
    for name in ("save", "resume"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--db", type=Path, required=True)
        cmd.add_argument("--project", required=True)
        cmd.add_argument("--revision", required=True)
        if name == "save":
            cmd.add_argument("--snapshot", type=Path, required=True)
        else:
            cmd.add_argument("--include-body", action="store_true")
    route = sub.add_parser("route")
    route.add_argument("--workflow", choices=tuple(team_workflow.WORKFLOWS), required=True)
    route.add_argument("--audit", type=Path, required=True)
    route.add_argument("--evidence", type=Path, required=True)
    route.add_argument("--policy", type=Path, required=True)
    route.add_argument("--classification", choices=("public", "private", "sensitive", "unknown"), required=True)
    route.add_argument("--budget", required=True)
    route.add_argument("--partial", action="store_true")
    route.add_argument("--side-effect", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            result = {"workflows": sorted(team_workflow.WORKFLOWS), "automatic_execution": False}
        elif args.command == "plan":
            result = team_workflow.plan(args.workflow, args.agent)
        elif args.command == "save":
            result = save_checkpoint(args.db, read_report(args.snapshot), args.project, args.revision)
        elif args.command == "resume":
            result = resume_checkpoint(args.db, args.project, args.revision, args.include_body)
        else:
            result = propose_routes(args.workflow, args.audit, read_report(args.evidence),
                                    read_report(args.policy), args.classification, args.budget,
                                    partial=args.partial, side_effect=args.side_effect)
    except (OSError, ValueError, KeyError, TypeError, RecursionError, sqlite3.Error, subprocess.SubprocessError):
        parser.exit(2, "Team operation refused; check scope, evidence, and inputs.\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return int(result.get("decision") in ("NO_GO", "NO_CHECKPOINT"))
