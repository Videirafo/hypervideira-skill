# Performance Engine

Measure local instruction assembly using synthetic workloads and the existing adaptive context engine. Compare all three profiles against loading the entire public master, governance and module instruction set, without duplicate files.

    python hypervideira.py performance --case mobile --samples 30

Cases: mobile, business, creative, audit, mixed. Use 5 to 100 repeated samples. Results contain actual character and UTF-8 byte counts, median and nearest-rank P95 wall and process CPU times, and peak traced Python allocations from a separate instrumented run. Each measurement starts with one warmup. Interpreter startup, model inference and network latency are excluded; OS cache state is uncontrolled. Python allocation peak is not process RSS or system memory. Run on a quiet machine and compare the same revision, workload, interpreter and environment. The full-bundle digest identifies the instruction baseline, not the entire software revision.

Byte reduction is reported only for a complete routed bundle; omitted modules or mandatory-context failures are visible and never credited as savings. Smaller text does not establish equivalent task quality. Token counts, model compliance, inference costs and actual client latency require separate authorized tests. No model calls, external dependencies or automatic optimization are performed. The tool reads only public instruction files and emits aggregate measurements, not prompt text or private project data.

Use the existing auditor for code inventory and exact duplication signals. Do not equate file counts or character reduction with maintainability. Keep performance evidence private unless it has passed publication review.
