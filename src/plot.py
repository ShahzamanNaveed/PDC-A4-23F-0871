"""
Automated Visualization for Parallel Performance Analyzer (Question 3 - Part C).

Reads results/metrics.csv and generates 5 plots saved to figures/:
  1. execution_time_vs_p.png
  2. speedup_vs_p.png (with ideal linear speedup dashed line)
  3. efficiency_vs_p.png
  4. overhead_vs_p.png
  5. dashboard.png (2x2 subplot dashboard of all 4 plots)
"""

import csv
from pathlib import Path
from typing import Dict, List

import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent.parent
METRICS_PATH = BASE_DIR / "results" / "metrics.csv"
FIGURES_DIR = BASE_DIR / "figures"


def load_metrics(csv_path: Path = METRICS_PATH) -> Dict[int, Dict[str, List[float]]]:
    """Load metrics.csv grouped by problem size n."""
    grouped: Dict[int, Dict[str, List[float]]] = {}
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            n = int(row["n"])
            bucket = grouped.setdefault(
                n,
                {"p": [], "t_p": [], "speedup": [], "efficiency": [], "overhead": []},
            )
            bucket["p"].append(int(row["p"]))
            bucket["t_p"].append(float(row["t_p_sec"]))
            bucket["speedup"].append(float(row["speedup"]))
            bucket["efficiency"].append(float(row["efficiency"]))
            bucket["overhead"].append(float(row["total_overhead_sec"]))
    return grouped


def _format_n_label(n: int) -> str:
    """Format n as 10^6, 10^7, 10^8 for clean plot legends."""
    exp = {10**6: "10^6", 10**7: "10^7", 10**8: "10^8"}
    return f"n = ${exp.get(n, str(n))}$"


def _plot_execution_time(ax, grouped: Dict[int, Dict[str, List[float]]]) -> None:
    for n, data in sorted(grouped.items()):
        ax.plot(data["p"], data["t_p"], marker="o", linewidth=2, label=_format_n_label(n))
    ax.set_title("Execution Time vs. Number of Processes (p)")
    ax.set_xlabel("Number of Processes (p)")
    ax.set_ylabel("Median Execution Time (seconds)")
    ax.set_xticks([1, 2, 4, 8])
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()


def _plot_speedup(ax, grouped: Dict[int, Dict[str, List[float]]]) -> None:
    p_vals = sorted({p for data in grouped.values() for p in data["p"]})
    ax.plot(p_vals, p_vals, linestyle="--", color="black", linewidth=1.8, label="Ideal Linear Speedup")
    for n, data in sorted(grouped.items()):
        ax.plot(data["p"], data["speedup"], marker="o", linewidth=2, label=_format_n_label(n))
    ax.set_title("Speedup vs. Number of Processes (p)")
    ax.set_xlabel("Number of Processes (p)")
    ax.set_ylabel("Speedup S = T_S / T_P (dimensionless)")
    ax.set_xticks([1, 2, 4, 8])
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()


def _plot_efficiency(ax, grouped: Dict[int, Dict[str, List[float]]]) -> None:
    for n, data in sorted(grouped.items()):
        ax.plot(data["p"], data["efficiency"], marker="o", linewidth=2, label=_format_n_label(n))
    ax.axhline(0.6, linestyle=":", color="gray", linewidth=1.4, label="E = 0.60 Threshold")
    ax.set_title("Parallel Efficiency vs. Number of Processes (p)")
    ax.set_xlabel("Number of Processes (p)")
    ax.set_ylabel("Efficiency E = S / p (dimensionless)")
    ax.set_xticks([1, 2, 4, 8])
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()


def _plot_overhead(ax, grouped: Dict[int, Dict[str, List[float]]]) -> None:
    for n, data in sorted(grouped.items()):
        ax.plot(data["p"], data["overhead"], marker="o", linewidth=2, label=_format_n_label(n))
    ax.set_title("Total Parallel Overhead (T_o) vs. Number of Processes (p)")
    ax.set_xlabel("Number of Processes (p)")
    ax.set_ylabel("Total Overhead T_o = p*T_P - T_S (seconds)")
    ax.set_xticks([1, 2, 4, 8])
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()


def generate_all_plots(
    metrics_csv: Path = METRICS_PATH,
    figures_dir: Path = FIGURES_DIR,
) -> None:
    """Generate all 4 individual figures and the combined 2x2 dashboard."""
    grouped = load_metrics(metrics_csv)
    figures_dir.mkdir(parents=True, exist_ok=True)

    individual_specs = [
        ("execution_time_vs_p.png", _plot_execution_time),
        ("speedup_vs_p.png", _plot_speedup),
        ("efficiency_vs_p.png", _plot_efficiency),
        ("overhead_vs_p.png", _plot_overhead),
    ]

    for filename, plot_fn in individual_specs:
        fig, ax = plt.subplots(figsize=(7, 5))
        plot_fn(ax, grouped)
        fig.tight_layout()
        out_path = figures_dir / filename
        fig.savefig(out_path, dpi=150)
        plt.close(fig)

    # Combined 2x2 dashboard figure
    fig, axes = plt.subplots(2, 2, figsize=(13, 10))
    _plot_execution_time(axes[0, 0], grouped)
    _plot_speedup(axes[0, 1], grouped)
    _plot_efficiency(axes[1, 0], grouped)
    _plot_overhead(axes[1, 1], grouped)
    fig.suptitle("Parallel Prime Counter Performance Dashboard (Option 2)", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(figures_dir / "dashboard.png", dpi=150)
    plt.close(fig)

    print(f"Saved 5 figures to {figures_dir}")


if __name__ == "__main__":
    generate_all_plots()
