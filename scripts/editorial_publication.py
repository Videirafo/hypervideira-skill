"""Retrospective editorial records from scoped, supplied Instagram observations.

No historical production provenance is inferred; no dispatch or training occurs.
"""
import argparse
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from .editorial_review import revision
from .editorial_exchange import SCOPE

def observe(raw):
    if not isinstance(raw,bytes) or not 0<len(raw)<=1024*1024:
        raise ValueError("bounded observation snapshot required")
    data=json.loads(raw)
    if not isinstance(data,dict) or data.get("source")!="Supermetrics Instagram Insights" or data.get("provenance")!="authenticated_connector":
        raise ValueError("unsupported source declaration")
    account=data.get("account")
    if not isinstance(account,str) or not SCOPE.fullmatch(account):
        raise ValueError("invalid account scope")
    observed=date.fromisoformat(data["retrieval_date"])
    start,end=date.fromisoformat(data["period_start"]),date.fromisoformat(data["period_end"])
    if start>end or end>observed or data.get("cache_used") is not False:
        raise ValueError("invalid observation window or cache")
    if data.get("metric_semantics")!="media_snapshot_not_period_deltas":
        raise ValueError("metric semantics required")
    rows=data.get("rows")
    if not isinstance(rows,list) or not 1<=len(rows)<=5000:
        raise ValueError("invalid observation rows")
    jobs={}
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("invalid row")
        post=row["media_id"]
        if not isinstance(post,str) or not re.fullmatch(r"[0-9]{1,80}",post):
            raise ValueError("invalid post ID")
        url=urlsplit(row["media_permalink"])
        if url.scheme!="https" or url.netloc not in ("www.instagram.com","instagram.com") or not re.fullmatch(r"/(?:reel|p)/[A-Za-z0-9_-]+/?",url.path) or url.query or url.fragment:
            raise ValueError("invalid permalink")
        published=datetime.fromisoformat(row["timestamp"])
        if published.date()>observed:
            raise ValueError("future post")
        if row["media_product_type"]!="REELS":
            raise ValueError("unsupported publication format")
        caption=row["media_caption"]
        if not isinstance(caption,str) or len(caption)>12000:
            raise ValueError("invalid caption")
        metrics=[row[k] for k in ("media_reach","media_saved","media_shares")]
        if any(x is not None and (type(x) is not int or not 0<=x<=10**12) for x in metrics):
            raise ValueError("invalid metrics")
        reach,saves,shares=metrics
        content={"origin":"retrospective_publication","platform":"instagram","account":account,
                 "post_id":post,"format":"vertical-video"}
        item={"job_id":revision(content),"content":content,"source":row["media_permalink"],
              "published_at":row["timestamp"],"caption":caption,
              "production_job_id":None,"production_provenance":"unknown",
              "status":"historical_observation","dispatch":"not_authorized","cost_ceiling":0,
              "metrics":{"reach":reach,"saves":saves,"shares":shares,
                         "save_share_per_reach":round((saves+shares)/reach,6) if reach and saves is not None and shares is not None else None}}
        if post in jobs and jobs[post]!=item:
            raise ValueError("conflicting observations for post")
        jobs[post]=item
    return {"schema":1,"account":account,"platform":"instagram","source_sha256":hashlib.sha256(raw).hexdigest(),
            "provenance_declared":data["provenance"],"source_authenticity":"not_independently_verified_by_importer",
            "retrieval_date":data["retrieval_date"],"period_start":data["period_start"],"period_end":data["period_end"],
            "metric_semantics":data["metric_semantics"],"jobs":sorted(jobs.values(),key=lambda j:j["content"]["post_id"]),
            "learning_status":"human_review_required","publication":"not_authorized"}

def compare(report, labels):
    """Compare observations with explicit analyst labels, not inferred causality."""
    if not isinstance(labels,dict) or set(labels)!={j["content"]["post_id"] for j in report["jobs"]}:
        raise ValueError("explicit label required for every observed post")
    rows=[]
    for j in report["jobs"]:
        label=labels[j["content"]["post_id"]]
        if not isinstance(label,str) or not label.strip() or len(label)>120:
            raise ValueError("invalid analyst label")
        rows.append({"job_id":j["job_id"],"post_id":j["content"]["post_id"],
                     "analyst_label":label,**j["metrics"]})
    return {"schema":1,"observation_revision":revision(report),"account":report["account"],
            "rows":sorted(rows,key=lambda r:(r["save_share_per_reach"] is None,-(r["save_share_per_reach"] or 0),r["post_id"])),
            "sample_size":len(rows),"causal_claims":False,"automatic_weight_updates":False,
            "learning_status":"hypotheses_only","limitations":["small_sample","different_post_ages","no_control_for_paid_distribution","no_original_production_link"],
            "publication":"not_authorized"}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("observe");a.add_argument("snapshot");a.add_argument("output")
    a=sub.add_parser("compare");a.add_argument("snapshot");a.add_argument("labels");a.add_argument("output")
    a=p.parse_args(argv)
    with Path(a.snapshot).open("rb") as f:
        report=observe(f.read(1024*1024+1))
    if a.action=="compare":
        with Path(a.labels).open("rb") as f:
            raw=f.read(1024*1024+1)
        if len(raw)>1024*1024:
            raise ValueError("labels too large")
        report=compare(report,json.loads(raw))
    with Path(a.output).open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=True,allow_nan=False)
    print(json.dumps({"status":"PASS","action":a.action,"count":len(report.get("jobs",report.get("rows",[]))),"publication":"not_authorized"}))
    return 0