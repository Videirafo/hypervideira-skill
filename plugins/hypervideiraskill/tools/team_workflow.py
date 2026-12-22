"""Original business workflow plans. Local, non-executing, and review-only."""
import argparse
import json
from pathlib import Path

if __package__:
    from .skill_selector import catalog, agent_profile, ROOT
else:
    from skill_selector import catalog, agent_profile, ROOT

WORKFLOWS = {
    "team-coordination": (["hyper-router","agent-handoff-contract","knowledge-memory"], ["objective and project scope","approved decisions and evidence","pending work"], "Assign owner, review criteria and handoff; verify receipt before claiming completion."),
    "campaign-optimization": (["paid-media-audit","creative-testing"], ["campaign export","budget ceiling","attribution window"], "Separate observed cost and results from hypotheses; draft experiments, do not change spend."),
    "performance-feedback": (["governance","documentation-handoff"], ["role expectations","documented observations","review period"], "Draft constructive feedback with human review; never infer protected traits or employee ranking."),
    "reputation-response": (["voice-of-customer","customer-agent"], ["authorized reviews","service policy","escalation owner"], "Separate factual complaints and draft responses; no fabricated reviews or automatic posting."),
    "supplier-diligence": (["research","governance"], ["selection criteria","documented supplier evidence","risk tolerance"], "Compare verifiable facts and gaps; human approval required before purchase."),
    "capacity-planning": (["product-strategy","data-analytics"], ["available hours","existing commitments","estimated effort"], "Compute capacity ranges, document assumptions; avoid individual surveillance or inferred performance."),
    "lead-qualification": (["sales-crm","voice-of-customer"], ["authorized leads","fit criteria","contact permission"], "Prioritize documented business fit; avoid sensitive attributes and unauthorized contact."),
    "receivables-review": (["sales-crm","event-reconciliation"], ["authorized invoices","payment records","due dates"], "Reconcile balances before drafting reminder; no payment request, debit or message without approval."),
    "responsibility-map": (["product-strategy","governance"], ["process owners","decision boundaries","dependencies"], "Assign accountable roles and escalation; avoid unilateral employment decisions."),
    "event-delivery": (["calendar-scheduling","multichannel-content"], ["event brief","capacity and constraints","approved communication"], "Prepare run of show and contingency; verify bookings separately."),
    "creator-partnerships": (["ugc-production","research"], ["public evidence","audience fit","rights and disclosure"], "Compare documented fit and rights; never promise reach or send offers automatically."),
    "staff-onboarding": (["documentation-handoff","education"], ["role scope","approved training materials","access owner"], "Prepare phased learning and access checklist; no account provisioning or private personnel data."),
    "partner-development": (["sales-crm","research"], ["mutual objectives","public or approved evidence","commercial constraints"], "Draft partnership options and diligence; no binding commitments."),
    "cashflow-scenarios": (["data-analytics","event-reconciliation"], ["opening balance","dated inflows and outflows","assumptions"], "Model baseline and stress scenarios; reconcile periods and require accounting review."),
    "referral-design": (["sales-crm","lifecycle-messaging"], ["eligibility rules","reward budget","consent requirements"], "Draft rules and fraud checks; no rewards or messages dispatched."),
    "email-outreach": (["sales-crm","lifecycle-messaging"], ["approved audience","contact basis","opt-out process"], "Draft relevant, truthful messages and suppression rules; no sending or scraping."),
    "ethical-sales-messaging": (["conversion-copy","voice-of-customer"], ["verified benefits","customer needs","claim evidence"], "Address objections without manipulation, fabricated urgency or unsupported claims."),
    "inventory-reorder": (["service-order-systems","data-analytics"], ["stock counts","demand history","lead times"], "Estimate reorder needs and exceptions; no purchases without inventory and human review."),
    "interview-design": (["research","voice-of-customer"], ["research objective","authorized participants","consent process"], "Prepare neutral questions and coding plan; no covert recording or sensitive inference."),
    "media-relations": (["multichannel-content","brand-content"], ["verified news angle","approved facts","media contact policy"], "Draft factual press material; no outreach or publicity claims without evidence."),
    "application-review": (["governance","documentation-handoff"], ["role-relevant minimum criteria","authorized application evidence","human reviewer"], "Prepare a neutral review checklist; never rank, score or automatically reject applicants."),
    "job-description": (["documentation-handoff","governance"], ["role responsibilities","required qualifications","approved terms"], "Draft inclusive role description and review for irrelevant restrictions; no publication or hiring decision."),
}

STAGES = ("scope", "input_review", "draft", "independent_review", "handoff")

def plan(workflow, agent=None, root=ROOT):
    if not isinstance(workflow, str) or workflow not in WORKFLOWS:
        raise ValueError("Unknown workflow")
    skills, inputs, acceptance = WORKFLOWS[workflow]
    available = catalog(root)
    if not all(skill in available for skill in skills):
        raise ValueError("Missing workflow skill")
    result = {
        "schema": 1, "workflow": workflow,
        "version": json.loads((Path(root) / "plugin.json").read_text(encoding="utf-8"))["version"],
        "skills": list(skills), "required_inputs": list(inputs),
        "stages": list(STAGES), "acceptance": acceptance,
        "decision": "REVIEW_ONLY", "human_review_required": True,
        "automatic_execution": False, "network_access": False,
        "authorization_granted": False,
    }
    if agent is not None:
        result["agent_profile"] = agent_profile(agent)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true")
    group.add_argument("--workflow", choices=tuple(WORKFLOWS))
    parser.add_argument("--agent")
    args = parser.parse_args()
    if args.list and args.agent:
        parser.error("--agent requires --workflow")
    try:
        result = {"workflows": sorted(WORKFLOWS), "execution": False} if args.list else plan(args.workflow, args.agent)
    except (OSError, ValueError, KeyError):
        parser.exit(2, "Invalid workflow or catalog\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))

if __name__ == "__main__":
    main()
