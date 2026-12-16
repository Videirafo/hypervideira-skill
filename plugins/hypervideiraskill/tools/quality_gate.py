"""Offline evaluator of supplied measurements. Does not inspect source or authenticate evidence."""
import argparse
import json
import math


def evaluate(data, expected_sha):
    if not isinstance(data, dict) or not isinstance(expected_sha, str) or not expected_sha.strip() or data.get('sha') != expected_sha:
        return {'status': 'BLOCKED', 'reasons': ['Missing or mismatched target SHA']}
    try:
        c, cov, sim, killed, survived = (data[k] for k in ('complexity', 'coverage_pct', 'similarity', 'killed', 'survived'))
        if type(c) is not int or not 1 <= c <= 10**6:
            raise ValueError('Invalid complexity')
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in (cov, sim)) or not 0 <= cov <= 100 or not 0 <= sim <= 1:
            raise ValueError('Invalid coverage or similarity')
        if any(type(v) is not int or v < 0 for v in (killed, survived)) or killed + survived == 0:
            raise ValueError('Missing or invalid mutation sample')
    except (KeyError, ValueError, OverflowError) as exc:
        return {'status': 'BLOCKED', 'reasons': [str(exc)]}
    crap = c*c*(1-cov/100)**3+c
    mutation = killed/(killed+survived)
    reasons = []
    if crap >= 10: reasons.append('CRAP >= 10')
    if sim >= .8: reasons.append('Similarity >= 0.8')
    if killed*5 < (killed+survived)*4: reasons.append('Mutation score < 80%')
    return {'status': 'FAIL' if reasons else 'PASS', 'crap': crap, 'mutation_pct': mutation*100, 'similarity': sim, 'reasons': reasons, 'scope': 'supplied metrics only'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metrics')
    parser.add_argument('--expected-sha')
    args = parser.parse_args()
    try:
        with open(args.metrics, encoding='utf-8') as f:
            result = evaluate(json.load(f), args.expected_sha)
    except (OSError, ValueError) as exc:
        result = {'status': 'BLOCKED', 'reasons': [str(exc)]}
    print(json.dumps(result, ensure_ascii=False))
    return {'PASS': 0, 'FAIL': 1, 'BLOCKED': 2}[result['status']]

if __name__ == '__main__':
    raise SystemExit(main())
