"""Measure local context assembly against the full public instruction bundle."""
import argparse
import hashlib
import json
import math
import statistics
import time
import tracemalloc

if __package__:
    from .harness import CORE, PROFILES, prepare, read_instruction
    from .validate import MODULES, ROOT
else:
    from harness import CORE, PROFILES, prepare, read_instruction
    from validate import MODULES, ROOT

CASES = {"mobile": "mobile game", "business": "saas crm",
         "creative": "video animation", "audit": "security audit code",
         "mixed": "mobile game saas design security release code"}
FULL = CORE + tuple("skills/" + m + "/SKILL.md" for m in MODULES
                    if m not in ("security", "quality"))

def full_bundle(root=ROOT):
    return "".join("### " + name + "\n" + read_instruction(root, name).rstrip() + "\n\n"
                   for name in FULL)

def distribution(values):
    return {"median_ms": round(statistics.median(values), 4),
            "p95_ms": round(sorted(values)[math.ceil(len(values) * .95) - 1], 4)}

def measure(fn, repeats):
    fn()  # warmup; intentionally excludes interpreter startup
    wall, cpu = [], []
    for _ in range(repeats):
        start_cpu = time.process_time_ns()
        start = time.perf_counter_ns()
        fn()
        wall.append((time.perf_counter_ns() - start) / 1e6)
        cpu.append((time.process_time_ns() - start_cpu) / 1e6)
    if tracemalloc.is_tracing():
        raise ValueError("Existing memory trace would interfere with measurement")
    tracemalloc.start()
    try:
        fn()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {"wall": distribution(wall), "cpu": distribution(cpu),
            "python_peak_traced_bytes": peak}

def run(case="mobile", repeats=20, root=ROOT):
    if case not in CASES or type(repeats) is not int or not 5 <= repeats <= 100:
        raise ValueError("Invalid benchmark case or sample count")
    baseline = full_bundle(root)
    baseline_bytes = len(baseline.encode("utf-8"))
    result = {"schema": 1, "case": case, "samples": repeats,
              "baseline": {"files": len(FULL), "characters": len(baseline),
                           "utf8_bytes": baseline_bytes,
                           "sha256": hashlib.sha256(baseline.encode("utf-8")).hexdigest(),
                           **measure(lambda: full_bundle(root), repeats)},
              "profiles": {}, "model_calls": 0, "token_count": None,
              "model_quality_verified": False}
    for profile in PROFILES:
        def load():
            return prepare(CASES[case], profile, root=root)
        report = load()
        content = report.get("instruction_bundle", "")
        size = len(content.encode("utf-8"))
        complete = report["decision"] == "READY_FOR_REVIEW"
        result["profiles"][profile] = {
            "decision": report["decision"], "characters": len(content),
            "utf8_bytes": size, "selected_files": len(report.get("selected_files", [])),
            "omitted_modules": report.get("omitted_modules", []),
            "mandatory_present": set(CORE) <= set(report.get("selected_files", [])),
            "byte_reduction_percent": round(100 * (1 - size / baseline_bytes), 2)
            if complete and baseline_bytes else None,
            **measure(load, repeats)}
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, default="mobile")
    parser.add_argument("--samples", type=int, default=20)
    args = parser.parse_args(argv)
    try:
        result = run(args.case, args.samples)
    except (ValueError, OSError):
        parser.exit(2, "Invalid benchmark inputs or instruction source\n")
    print(json.dumps(result, indent=2))
    return 0
