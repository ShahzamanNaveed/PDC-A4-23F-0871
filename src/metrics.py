"""
Metrics Engine for Parallel Performance Analyzer (Question 3 - Part B).

Reads results/raw_timings.csv, computes median execution times for serial (T_S)
and parallel (T_P) runs, calculates Speedup, Efficiency, Cost, Total Overhead,
and Amdahl's Serial Fraction, writes results/metrics.csv, prints a formatted
terminal table, and estimates the problem size needed to maintain E >= 0.6
as p doubles (Bonus).
"""

import csv
import math
import statistics
from pathlib import Path
from typing import Dict, List, Optional, Tuple


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_TIMINGS_PATH = BASE_DIR / "results" / "raw_timings.csv"
METRICS_PATH = BASE_DIR / "results" / "metrics.csv"


def compute_speedup(t_s: float, t_p: float) -> float:
    """Compute speedup S = T_S / T_P."""
    if t_p <= 0:
        return 0.0
    return t_s / t_p


def compute_efficiency(speedup: float, p: int) -> float:
    """Compute parallel efficiency E = S / p."""
    if p <= 0:
        return 0.0
    return speedup / p


def compute_cost(p: int, t_p: float) -> float:
    """Compute parallel cost C = p * T_P."""
    return p * t_p


def compute_total_overhead(p: int, t_p: float, t_s: float) -> float:
    """Compute total parallel overhead T_o = p * T_P - T_S."""
    return (p * t_p) - t_s


def compute_serial_fraction(speedup: float, p: int) -> Optional[float]:
    """Compute Amdahl's experimentally determined serial fraction f = (1/S - 1/p) / (1 - 1/p)."""
    if p <= 1 or speedup <= 0:
        return None
    return (1.0 / speedup - 1.0 / p) / (1.0 - 1.0 / p)


def load_median_timings(csv_path: Path = RAW_TIMINGS_PATH) -> Tuple[Dict[int, float], Dict[Tuple[int, int], float]]:
    """Load raw_timings.csv and return median T_S[n] and T_P[(n, p)]."""
    serial_runs: Dict[int, List[float]] = {}
    parallel_runs: Dict[Tuple[int, int], List[float]] = {}

    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            n = int(row["n"])
            p_raw = row["p"].strip()
            time_sec = float(row["time_sec"])
            if p_raw.lower() == "serial" or p_raw == "0":
                serial_runs.setdefault(n, []).append(time_sec)
            else:
                p = int(p_raw)
                parallel_runs.setdefault((n, p), []).append(time_sec)

    t_s_medians = {n: statistics.median(times) for n, times in serial_runs.items()}
    t_p_medians = {key: statistics.median(times) for key, times in parallel_runs.items()}
    return t_s_medians, t_p_medians


def estimate_isoefficiency_problem_sizes(rows: List[Dict[str, object]], target_efficiency: float = 0.6) -> List[str]:
    """
    Estimate the problem size n required to maintain E >= target_efficiency as p doubles.

    Using E = 1 / (1 + T_o / T_S) >= 0.6  =>  T_S >= 1.5 * T_o.
    For our segmented sieve, T_S scales roughly linearly with n (with log log n factor,
    modeled empirically as T_S(n) ~ c * n), while T_o(p) grows with p due to process
    spawn and IPC overhead. We fit c from the largest n and report projected n for p = 2, 4, 8, 16.
    """
    lines: List[str] = []
    n_values = sorted({int(r["n"]) for r in rows})
    if not n_values:
        return lines

    largest_n = n_values[-1]
    t_s_largest = next(float(r["t_s_sec"]) for r in rows if int(r["n"]) == largest_n)
    sec_per_unit = t_s_largest / largest_n

    # Collect observed overhead T_o at largest_n for each p > 1
    overhead_by_p: Dict[int, float] = {}
    for r in rows:
        if int(r["n"]) == largest_n and int(r["p"]) > 1:
            overhead_by_p[int(r["p"])] = max(float(r["total_overhead_sec"]), 1e-6)

    if not overhead_by_p:
        return lines

    factor = target_efficiency / (1.0 - target_efficiency)  # 0.6 / 0.4 = 1.5

    # Estimate overhead growth rate per doubling of p
    p_sorted = sorted(overhead_by_p.keys())
    if len(p_sorted) >= 2:
        ratios = [
            overhead_by_p[p_sorted[i]] / overhead_by_p[p_sorted[i - 1]]
            for i in range(1, len(p_sorted))
            if overhead_by_p[p_sorted[i - 1]] > 0
        ]
        avg_growth = statistics.mean(ratios) if ratios else 2.0
    else:
        avg_growth = 2.0

    lines.append(f"Bonus — Isoefficiency Estimate (Target Efficiency E >= {target_efficiency:.1f}):")
    lines.append(f"  Empirical serial rate: {sec_per_unit * 1e6:.4f} s per 10^6 numbers")
    lines.append(f"  Required condition   : T_S(n) >= {factor:.2f} * T_o(p)")

    last_p = p_sorted[-1]
    last_to = overhead_by_p[last_p]
    for p_val in [2, 4, 8, 16]:
        if p_val in overhead_by_p:
            est_to = overhead_by_p[p_val]
            tag = "observed T_o"
        else:
            doublings = math.log2(p_val / last_p)
            est_to = last_to * (avg_growth ** doublings)
            tag = "projected T_o"
        req_ts = factor * est_to
        req_n = req_ts / sec_per_unit
        lines.append(
            f"  p = {p_val:2d} ({tag:12s} = {est_to:.4f} s) -> Estimated min n ≈ {req_n:,.0f}"
        )
    return lines


def compute_and_save_metrics(
    raw_csv: Path = RAW_TIMINGS_PATH,
    out_csv: Path = METRICS_PATH,
) -> List[Dict[str, object]]:
    """Compute all 5 PDC metrics from raw_timings.csv, save metrics.csv, and print summary."""
    t_s_medians, t_p_medians = load_median_timings(raw_csv)
    rows: List[Dict[str, object]] = []

    for (n, p) in sorted(t_p_medians.keys()):
        if n not in t_s_medians:
            raise KeyError(f"Missing serial baseline (T_S) for n={n} in {raw_csv}")
        t_s = t_s_medians[n]
        t_p = t_p_medians[(n, p)]
        speedup = compute_speedup(t_s, t_p)
        efficiency = compute_efficiency(speedup, p)
        cost = compute_cost(p, t_p)
        overhead = compute_total_overhead(p, t_p, t_s)
        serial_frac = compute_serial_fraction(speedup, p)

        rows.append({
            "n": n,
            "p": p,
            "t_s_sec": t_s,
            "t_p_sec": t_p,
            "speedup": speedup,
            "efficiency": efficiency,
            "cost_sec": cost,
            "total_overhead_sec": overhead,
            "serial_fraction_f": serial_frac,
        })

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "n",
        "p",
        "t_s_sec",
        "t_p_sec",
        "speedup",
        "efficiency",
        "cost_sec",
        "total_overhead_sec",
        "serial_fraction_f",
    ]
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({
                "n": r["n"],
                "p": r["p"],
                "t_s_sec": f"{r['t_s_sec']:.6f}",
                "t_p_sec": f"{r['t_p_sec']:.6f}",
                "speedup": f"{r['speedup']:.4f}",
                "efficiency": f"{r['efficiency']:.4f}",
                "cost_sec": f"{r['cost_sec']:.6f}",
                "total_overhead_sec": f"{r['total_overhead_sec']:.6f}",
                "serial_fraction_f": "" if r["serial_fraction_f"] is None else f"{r['serial_fraction_f']:.4f}",
            })

    print_metrics_table(rows)
    return rows


def print_metrics_table(rows: List[Dict[str, object]]) -> None:
    """Print a cleanly formatted table of all computed metrics to the terminal."""
    header = (
        f"{'n':>11} | {'p':>2} | {'T_S (s)':>9} | {'T_P (s)':>9} | "
        f"{'Speedup':>8} | {'Eff (E)':>8} | {'Cost (s)':>9} | {'T_o (s)':>9} | {'Serial f':>9}"
    )
    sep = "-" * len(header)
    print("\n" + sep)
    print("PARALLEL PERFORMANCE METRICS (Median of 5 Runs)")
    print(sep)
    print(header)
    print(sep)
    for r in rows:
        f_str = "N/A" if r["serial_fraction_f"] is None else f"{r['serial_fraction_f']:9.4f}"
        print(
            f"{int(r['n']):>11,} | {int(r['p']):>2} | {float(r['t_s_sec']):>9.4f} | "
            f"{float(r['t_p_sec']):>9.4f} | {float(r['speedup']):>8.4f} | "
            f"{float(r['efficiency']):>8.4f} | {float(r['cost_sec']):>9.4f} | "
            f"{float(r['total_overhead_sec']):>9.4f} | {f_str}"
        )
    print(sep)

    bonus_lines = estimate_isoefficiency_problem_sizes(rows)
    if bonus_lines:
        print("\n".join(bonus_lines))
        print(sep + "\n")


if __name__ == "__main__":
    compute_and_save_metrics()
