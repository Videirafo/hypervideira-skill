"""Optional read-only metadata queries for the GitMK SBOM; never install packages."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import Request, urlopen

from .gitmk_sbom import identity, LICENSE, osv_query
from .skill_static_audit import _read


def fetch(url, data=None):
    headers={"User-Agent":"GitMK-ReadOnly-Audit"}
    if data is not None: headers["Content-Type"]="application/json"
    with urlopen(Request(url,data=data,headers=headers),timeout=30) as response:
        raw=response.read(2_000_001)
    if len(raw)>2_000_000: raise ValueError("Response too large")
    return json.loads(raw),hashlib.sha256(raw).hexdigest()


def advisory_batch(chunk):
    raw=osv_query(chunk)
    base={"queries_sha256":hashlib.sha256(raw).hexdigest()}
    try:
        value,digest=fetch("https:"+"//api.osv.dev/v1/querybatch",raw)
        rows=value["results"]
        if len(rows)!=len(chunk): raise ValueError("Response length mismatch")
        results=[]
        for component,row in zip(chunk,rows):
            if not isinstance(row,dict) or set(row)-{"vulns","next_page_token"} or row.get("next_page_token"):
                raise ValueError("Unsupported advisory response")
            ids=sorted({v["id"] for v in row.get("vulns",[])})
            if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,120}",x) for x in ids):
                raise ValueError("Invalid advisory ID")
            results.append({"purl":component["purl"],"ids":ids})
        return {**base,"response_sha256":digest,"results":results}
    except (OSError,ValueError,TypeError,KeyError) as e:
        return {**base,"error":type(e).__name__,"results":[]}


def registry_observation(component):
    name,version=component["name"],component["version"]
    ecosystem=component["ecosystem"]
    if ecosystem=="npm":
        url="https:"+"//registry.npmjs.org/"+quote(name,safe="")+"/"+quote(version,safe="")
    elif ecosystem=="pypi":
        url="https:"+"//pypi.org/pypi/"+quote(name,safe="")+"/"+quote(version,safe="")+"/json"
    else:
        raise ValueError("Unsupported registry")
    try:
        value,digest=fetch(url)
        observed=value if ecosystem=="npm" else value["info"]
        purl,_=identity(ecosystem,observed["name"],observed["version"])
        if component["purl"]!=purl: raise ValueError("Registry identity mismatch")
        license_value=observed.get("license_expression") or observed.get("license")
        if not isinstance(license_value,str) or not LICENSE.fullmatch(license_value): license_value=None
        return {"purl":component["purl"],"status":"metadata-observed","license":license_value,"sha256":digest}
    except (OSError,ValueError,TypeError,KeyError):
        return {"purl":component["purl"],"status":"unavailable","license":None,"sha256":None}


def lookup(inventory):
    rows=inventory["components"]
    if not 0<len(rows)<=5000 or len({c["purl"] for c in rows})!=len(rows):
        raise ValueError("Invalid lookup scope")
    for c in rows:
        if c["ecosystem"] not in {"npm","pypi"} or identity(c["ecosystem"],c["name"],c["version"])[0]!=c["purl"]:
            raise ValueError("Invalid component identity")
    candidates=[x for x in rows if x["direct_name_match"] and not x["declared_licenses"]]
    with ThreadPoolExecutor(max_workers=3) as pool:
        batches=list(pool.map(advisory_batch,[rows[i:i+75] for i in range(0,len(rows),75)]))
    with ThreadPoolExecutor(max_workers=6) as pool:
        registry=list(pool.map(registry_observation,candidates))
    return {"osv":batches,"registry":registry}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory",type=Path)
    args=parser.parse_args()
    print(json.dumps(lookup(_read(args.inventory.resolve())),separators=(",",":")))


if __name__=="__main__":
    main()
