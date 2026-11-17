"""Measure model startup and classifier service latency on a repeatable synthetic input."""

import argparse
import json
import math
import os
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.assets import sha256
from server.config import ROOT, VERSION
from server.registry import ASSETS, ModelRegistry
from server.schemas import ClassifyRequest
from server.services import AnalysisService


def peak_process_memory_bytes():
    if sys.platform == "win32":
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return int(result.stdout.strip()) if result.returncode == 0 else None
    if sys.platform in ("linux", "darwin"):
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return peak if sys.platform == "darwin" else peak * 1024
    return None


def benchmark(repeats):
    sequence = "".join(random.Random(0).choices("ACGT", k=1000))
    request = ClassifyRequest(sequence=sequence, compute_saliency=True)
    registry = ModelRegistry()
    service = AnalysisService(registry)
    start = perf_counter()
    service.classify(request)
    cold = perf_counter() - start
    warm = []
    for _ in range(repeats):
        start = perf_counter()
        service.classify(request)
        warm.append(perf_counter() - start)
    warm.sort()
    return {
        "app_version": VERSION,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "logical_cpus": os.cpu_count(),
        "classifier_sha256": sha256(ROOT / ASSETS["classifier"]),
        "sequence_length": len(sequence),
        "attribution": True,
        "repetitions": repeats,
        "cold_classifier_load_and_service_seconds": cold,
        "warm_service_p95_seconds": warm[math.ceil(0.95 * repeats) - 1],
        "warm_service_median_seconds": median(warm),
        "peak_process_memory_bytes": peak_process_memory_bytes(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=25)
    args = parser.parse_args()
    if not 1 <= args.repeats <= 200:
        parser.error("--repeats must be between 1 and 200")
    print(json.dumps(benchmark(args.repeats), indent=2))


if __name__ == "__main__":
    main()
