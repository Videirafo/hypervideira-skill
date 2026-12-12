"""Read-only release triage and revision-bound commercial evidence."""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

CONTROLS = {
    "privacy": r"privacy|privacidade|lgpd",
    "terms": r"terms|termos|cookie",
    "cookie_controls": r"cookie|consent",
    "provider_contact": r"contact|contato|support|suporte",
    "pricing_renewal": r"billing|subscription|assinatura|pricing|planos",
    "cancellation": r"cancel",
    "refunds": r"refund|reembolso|estorno",
    "acceptance": r"consent|aceite",
    "data_minimization": r"retention|retencao|deletion|delete.account",
    "tracking": r"analytics|pixel|tracking",
    "tenant_isolation": r"rls|row.level|tenant|multitenant",
}
CORE = {"privacy", "data_minimization"}
CYCLES = tuple(f"C{i:02}" for i in range(1, 13))

def scan_names(names):
    return {key: {"status": "UNKNOWN", "filename_signals": sum(
        bool(re.search(pattern, name, re.I)) for name in names)}
        for key, pattern in CONTROLS.items()}

def scan(repo):
    root = Path(repo).resolve(strict=True)
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], timeout=20)
    if Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() != root:
        raise ValueError("repository root required")
    revision = git("rev-parse", "HEAD").decode().strip()
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("invalid revision")
    names = git("ls-tree", "-rz", "--name-only", revision).decode("utf-8", "replace").split("\0")
    return {"revision": revision, "source": "tracked_paths_only",
            "controls": scan_names([n for n in names if n]),
            "decision": "REVIEW_REQUIRED", "deployment_verified": False}

def batch(manifest):
    if not isinstance(manifest, list) or len(manifest) > 200:
        raise ValueError("bounded manifest required")
    results = []
    seen = set()
    for item in manifest:
        if not isinstance(item, dict) or not isinstance(item.get("repo"), str) or item["repo"] in seen:
            raise ValueError("invalid or duplicate repository")
        seen.add(item["repo"])
        result = {"repo": item["repo"], "default_branch": item.get("default_branch"),
                  "local_branch": item.get("local_branch")}
        if not item.get("path"):
            result["status"] = "NO_LOCAL_CHECKOUT"
        else:
            try:
                result.update(scan(item["path"]))
                result["status"] = "STATIC_TRIAGE_ONLY"
            except (OSError, ValueError, subprocess.SubprocessError):
                result["status"] = "UNAVAILABLE"
        results.append(result)
    return {"repositories": results, "total": len(results),
            "inspected": sum(r["status"] == "STATIC_TRIAGE_ONLY" for r in results),
            "publication": "not_authorized"}

def evaluate(report):
    if not isinstance(report, dict) or not re.fullmatch(r"[a-f0-9]{40}", str(report.get("revision", ""))):
        raise ValueError("exact revision required")
    controls = report.get("controls", {})
    if not isinstance(controls, dict) or set(controls) - set(CONTROLS):
        raise ValueError("unknown controls")
    blockers = []
    for key in CONTROLS:
        item = controls.get(key, {})
        if not isinstance(item, dict):
            raise ValueError("invalid control")
        status = item.get("status", "UNKNOWN")
        if status not in ("PASS", "FAIL", "UNKNOWN", "N/A"):
            raise ValueError("invalid status")
        evidence = item.get("evidence")
        has_evidence = isinstance(evidence, str) and bool(evidence.strip())
        if status == "PASS":
            if not has_evidence or item.get("revision") != report["revision"]:
                blockers.append(key)
        elif status == "N/A":
            if key in CORE or not has_evidence or item.get("revision") != report["revision"]:
                blockers.append(key)
        else:
            blockers.append(key)
    if report.get("legal_review") != "reviewed" or not isinstance(report.get("legal_evidence"), str) or not report["legal_evidence"].strip() or report.get("legal_revision") != report["revision"]:
        blockers.append("legal_review")
    return {"decision": "NO-GO" if blockers else "READY_FOR_HUMAN_REVIEW",
            "blockers": blockers, "evidence_authenticity": "not_verified",
            "publication": "not_authorized"}

def probe():
    tools = ("ffmpeg", "ffprobe", "hyperframes", "whisper", "edge-tts", "node")
    return {"engines": {name: "FOUND_ON_PATH" if shutil.which(name) else "NOT_ON_PATH"
                        for name in tools}, "runtime_verified": False,
            "network_used": False, "installation_attempted": False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    s = sub.add_parser("scan")
    s.add_argument("repo")
    e = sub.add_parser("evaluate")
    e.add_argument("report", type=Path)
    sub.add_parser("probe")
    b = sub.add_parser("batch")
    b.add_argument("manifest", type=Path)
    b.add_argument("output", type=Path)
    a = parser.parse_args(argv)
    if a.action == "scan":
        result = scan(a.repo)
    elif a.action == "batch":
        if a.manifest.stat().st_size > 1024 * 1024:
            raise ValueError("manifest too large")
        result = batch(json.loads(a.manifest.read_text(encoding="utf-8")))
        with a.output.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        result = {key: value for key, value in result.items() if key != "repositories"}
    elif a.action == "evaluate":
        if a.report.stat().st_size > 1024 * 1024:
            raise ValueError("report too large")
        result = evaluate(json.loads(a.report.read_text(encoding="utf-8")))
    else:
        result = probe()
    print(json.dumps(result, indent=2))
    return int(result.get("decision") == "NO-GO")

if __name__ == "__main__":
    raise SystemExit(main())
