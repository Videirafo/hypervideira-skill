"""Offline review handoff and scoped import of owner-exported metrics."""
import argparse
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
from .editorial_bridge import read_json
from .editorial_plan import FORMATS
from .editorial_review import revision

DIGEST = re.compile(r"[a-f0-9]{64}\Z")
SCOPE = re.compile(r"[a-zA-Z0-9_-]{1,80}\Z")
FIELDS = ("platform", "account", "post_id", "job_id", "period_start", "period_end", "reach", "saves", "shares")
PLATFORMS = {"instagram", "facebook", "youtube", "tiktok", "other"}

def packet(job, media):
    c = job["content"]
    if job.get("job_id") != revision(c) or job.get("dispatch") != "not_authorized" or job.get("cost_ceiling") != 0 or c.get("format") not in FORMATS:
        raise ValueError("invalid editorial job")
    path = Path(media)
    if path.is_symlink() or not path.is_file() or path.suffix.lower() not in (".mp4", ".png", ".jpg", ".jpeg") or not 0 < path.stat().st_size <= 512*1024*1024:
        raise ValueError("bounded local media required")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    payload = {"schema":1,"job_id":job["job_id"],"media_sha256":digest,"format":c["format"],"review_required":True,"publication":"not_authorized"}
    return {**payload,"revision":revision(payload)}

def import_metrics(raw, platform, account, start, end, provenance):
    if platform not in PLATFORMS or not isinstance(account,str) or not SCOPE.fullmatch(account):
        raise ValueError("explicit account scope required")
    if provenance not in ("owner_export", "synthetic"):
        raise ValueError("unknown provenance")
    lo,hi = date.fromisoformat(start),date.fromisoformat(end)
    if lo > hi:
        raise ValueError("invalid window")
    if not isinstance(raw,bytes) or not 0 < len(raw) <= 1024*1024:
        raise ValueError("bounded CSV required")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    if reader.fieldnames != list(FIELDS):
        raise ValueError("use canonical CSV header")
    results = {}
    for index,row in enumerate(reader):
        if index >= 5000:
            raise ValueError("too many rows")
        if set(row) != set(FIELDS) or any(v is None for v in row.values()):
            raise ValueError("malformed CSV row")
        if (row["platform"],row["account"],row["period_start"],row["period_end"]) != (platform,account,start,end):
            raise ValueError("mixed scope or metric window")
        if not SCOPE.fullmatch(row["post_id"]) or not DIGEST.fullmatch(row["job_id"]):
            raise ValueError("invalid post or job identity")
        vals=[]
        for k in ("reach","saves","shares"):
            v=row[k]
            if v == "":
                vals.append(None)
            elif re.fullmatch(r"[0-9]{1,12}",v):
                vals.append(int(v))
            else:
                raise ValueError("invalid metric")
        reach,saves,shares=vals
        result={**row,"reach":reach,"saves":saves,"shares":shares,
                "save_share_per_reach":round((saves+shares)/reach,6) if reach and saves is not None and shares is not None else None}
        key=row["post_id"]
        if key in results and result != results[key]:
            raise ValueError("conflicting duplicate post")
        results[key]=result
    if not results:
        raise ValueError("empty export")
    return {"schema":1,"source_sha256":hashlib.sha256(raw).hexdigest(),"platform":platform,"account":account,
            "period_start":start,"period_end":end,"provenance":provenance,
            "evidence_authenticity":"not_verified","network_used":False,
            "metrics":sorted(results.values(),key=lambda r:(r["save_share_per_reach"] is None,-(r["save_share_per_reach"] or 0),r["post_id"]))}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("packet");a.add_argument("job");a.add_argument("media");a.add_argument("output")
    a=sub.add_parser("metrics");a.add_argument("csv");a.add_argument("output")
    a.add_argument("--platform",required=True,choices=sorted(PLATFORMS));a.add_argument("--account",required=True)
    a.add_argument("--start",required=True);a.add_argument("--end",required=True)
    a.add_argument("--provenance",required=True,choices=("owner_export","synthetic"))
    a=p.parse_args(argv)
    if a.action=="packet":
        result=packet(read_json(a.job),a.media)
    else:
        with Path(a.csv).open("rb") as f:raw=f.read(1024*1024+1)
        result=import_metrics(raw,a.platform,a.account,a.start,a.end,a.provenance)
    with Path(a.output).open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,ensure_ascii=True,allow_nan=False)
    print(json.dumps({"output_created":True,"action":a.action,"publication":"not_authorized"}))
    return 0
