"""
Parallel Performance Analyzer — End-to-End Runner (Question 3 - Part A).

Workload: Option 2 — Count of primes up to n (Segmented Sieve of Eratosthenes).
Benchmarks:
  - Serial baseline (T_S)
  - Parallel using Python multiprocessing for p = 1, 2, 4, 8
  - Problem sizes n = 10^6, 10^7, 10^8
  - 5 repetitions per configuration, saved to results/raw_timings.csv
Then invokes metrics.py and plot.py to generate results/metrics.csv and figures/.
"""

import argparse
import csv
import math
import multiprocessing as mp
import time
from pathlib import Path
from typing import List, Tuple

from metrics import compute_and_save_metrics
from plot import generate_all_plots


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_TIMINGS_PATH = BASE_DIR / "results" / "raw_timings.csv"

WORKLOAD_NAME = "prime_count_sieve"
PROBLEM_SIZES = [10**6, 10**7, 10**8]
PROCESS_COUNTS = [1, 2, 4, 8]
NUM_RUNS = 5
SEGMENT_SIZE = 262144  # 256 KB L2-cache-friendly segment size

# Known exact prime counts pi(n) for correctness verification
EXPECTED_PRIMES = {
    10**6: 78498,
    10**7: 664579,
    10**8: 5761455,
}


def _simple_sieve(limit: int) -> List[int]:
    """Return all primes <= limit using a bytearray Sieve of Eratosthenes."""
    if limit < 2:
        return []
    is_prime = bytearray([1]) * (limit + 1)
    is_prime[0] = 0
    is_prime[1] = 0
    for p in range(2, math.isqrt(limit) + 1):
        if is_prime[p]:
            start = p * p
            count = ((limit - start) // p) + 1
            is_prime[start::p] = b"\x00" * count
    return [i for i in range(2, limit + 1) if is_prime[i]]


def _sieve_range(args: Tuple[int, int, List[int]]) -> int:
    """Count primes in [low, high] using precomputed base primes <= sqrt(high)."""
    low, high, base_primes = args
    if high < low:
        return 0
    total = 0
    for seg_low in range(low, high + 1, SEGMENT_SIZE):
        seg_high = min(seg_low + SEGMENT_SIZE - 1, high)
        seg_len = seg_high - seg_low + 1
        seg = bytearray([1]) * seg_len
        for p in base_primes:
            if p * p > seg_high:
                break
            start = ((seg_low + p - 1) // p) * p
            if start < p * p:
                start = p * p
            if start <= seg_high:
                offset = start - seg_low
                count = ((seg_high - start) // p) + 1
                seg[offset::p] = b"\x00" * count
        total += seg.count(1)
    return total


def count_primes_serial(n: int) -> int:
    """Fastest single-threaded prime counter up to n via segmented sieve."""
    if n < 2:
        return 0
    limit = math.isqrt(n)
    base_primes = _simple_sieve(limit)
    count = len(base_primes)
    if limit + 1 <= n:
        count += _sieve_range((limit + 1, n, base_primes))
    return count


def count_primes_parallel(n: int, p: int, pool=None) -> int:
    """Parallel prime counter up to n using p multiprocessing workers."""
    if n < 2:
        return 0
    limit = math.isqrt(n)
    base_primes = _simple_sieve(limit)
    count = len(base_primes)
    if limit + 1 > n:
        return count

    start = limit + 1
    total_len = n - start + 1
    chunk = math.ceil(total_len / p)
    tasks: List[Tuple[int, int, List[int]]] = []
    for i in range(p):
        lo = start + i * chunk
        hi = min(lo + chunk - 1, n)
        if lo <= hi:
            tasks.append((lo, hi, base_primes))

    if pool is not None:
        results = pool.map(_sieve_range, tasks)
    else:
        with mp.Pool(processes=p) as local_pool:
            results = local_pool.map(_sieve_range, tasks)
    return count + sum(results)


def run_benchmarks(out_csv: Path = RAW_TIMINGS_PATH) -> None:
    """Run serial and parallel benchmarks for all (n, p) combinations and save CSV."""
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    for n in PROBLEM_SIZES:
        expected = EXPECTED_PRIMES[n]
        print(f"\n=== Benchmarking n = {n:,} (expected pi(n) = {expected:,}) ===")

        # Serial baseline (T_S)
        for run in range(1, NUM_RUNS + 1):
            t0 = time.perf_counter()
            res = count_primes_serial(n)
            elapsed = time.perf_counter() - t0
            assert res == expected, f"Serial mismatch for n={n}: got {res}, expected {expected}"
            rows.append([WORKLOAD_NAME, n, "serial", run, f"{elapsed:.6f}"])
            print(f"  serial | run {run}/{NUM_RUNS} | {elapsed:.4f} s")

        # Parallel runs (p = 1, 2, 4, 8) — Pool initialized outside timed region (like MPI_Init)
        for p in PROCESS_COUNTS:
            with mp.Pool(processes=p) as pool:
                # Warm up worker processes once before timing
                pool.map(_sieve_range, [(2, 1, [])] * p)
                for run in range(1, NUM_RUNS + 1):
                    t0 = time.perf_counter()
                    res = count_primes_parallel(n, p, pool=pool)
                    elapsed = time.perf_counter() - t0
                    assert res == expected, f"Parallel mismatch for n={n}, p={p}: got {res}, expected {expected}"
                    rows.append([WORKLOAD_NAME, n, p, run, f"{elapsed:.6f}"])
                    print(f"  p = {p:2d} | run {run}/{NUM_RUNS} | {elapsed:.4f} s")

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["workload", "n", "p", "run", "time_sec"])
        writer.writerows(rows)

    print(f"\nSaved raw timings to {out_csv}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Parallel Performance Analyzer (Option 2: Prime Counter)")
    parser.add_argument("--skip-bench", action="store_true", help="Skip benchmarking and recompute metrics/plots from existing CSV")
    args = parser.parse_args()

    if not args.skip_bench:
        run_benchmarks()
    compute_and_save_metrics()
    generate_all_plots()


if __name__ == "__main__":
    mp.freeze_support()
    main()
