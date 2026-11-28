# Parallel Performance Analyzer — Prime Counter (`PDC-A4-23F-0871`)

## Overview
This project benchmarks and analyzes the parallel performance of **Option 2: Count of primes up to $n$** using a cache-friendly **Segmented Sieve of Eratosthenes** in Python. It compares a fast single-threaded serial baseline ($T_S$) against a multi-process implementation using Python's `multiprocessing.Pool` across $p \in \{1, 2, 4, 8\}$ worker processes and problem sizes $n \in \{10^6, 10^7, 10^8\}$, recording the median of 5 runs per configuration.

- **Chosen Workload:** Option 2 — Count of primes up to $n$
- **Roll Number:** `23F-0871`

---

## Machine Specifications
- **CPU Model:** 11th Gen Intel(R) Core(TM) i5-1145G7 @ 2.60GHz
- **Cores / Threads:** 4 Physical Cores / 8 Logical Processors (Hyper-Threading)
- **RAM:** 15.73 GB
- **Operating System:** Windows 11 (64-bit)
- **Python Version:** Python 3.14.3

---

## Installation & Usage

Install dependencies:
```bash
pip install -r requirements.txt
```

Run the entire pipeline (benchmarks, metrics calculation, and plot generation) with one command:
```bash
python src/main.py
```

---

## Results Table

```text
--------------------------------------------------------------------------------------------------
PARALLEL PERFORMANCE METRICS (Median of 5 Runs)
--------------------------------------------------------------------------------------------------
          n |  p |   T_S (s) |   T_P (s) |  Speedup |  Eff (E) |  Cost (s) |   T_o (s) |  Serial f
--------------------------------------------------------------------------------------------------
  1,000,000 |  1 |    0.0030 |    0.0026 |   1.1380 |   1.1380 |    0.0026 |   -0.0004 | N/A
  1,000,000 |  2 |    0.0030 |    0.0037 |   0.7921 |   0.3961 |    0.0075 |    0.0045 |    1.5248
  1,000,000 |  4 |    0.0030 |    0.0050 |   0.5966 |   0.1492 |    0.0199 |    0.0169 |    1.9015
  1,000,000 |  8 |    0.0030 |    0.0073 |   0.4064 |   0.0508 |    0.0583 |    0.0553 |    2.6693
 10,000,000 |  1 |    0.0638 |    0.0346 |   1.8421 |   1.8421 |    0.0346 |   -0.0292 | N/A
 10,000,000 |  2 |    0.0638 |    0.0235 |   2.7172 |   1.3586 |    0.0470 |   -0.0168 |   -0.2639
 10,000,000 |  4 |    0.0638 |    0.0151 |   4.2351 |   1.0588 |    0.0603 |   -0.0035 |   -0.0185
 10,000,000 |  8 |    0.0638 |    0.0196 |   3.2607 |   0.4076 |    0.1566 |    0.0928 |    0.2076
100,000,000 |  1 |    0.3965 |    0.6669 |   0.5945 |   0.5945 |    0.6669 |    0.2704 | N/A
100,000,000 |  2 |    0.3965 |    0.3577 |   1.1085 |   0.5542 |    0.7153 |    0.3189 |    0.8042
100,000,000 |  4 |    0.3965 |    0.2488 |   1.5937 |   0.3984 |    0.9951 |    0.5986 |    0.5033
100,000,000 |  8 |    0.3965 |    0.1924 |   2.0606 |   0.2576 |    1.5393 |    1.1428 |    0.4118
--------------------------------------------------------------------------------------------------
Bonus — Isoefficiency Estimate (Target Efficiency E >= 0.6):
  Empirical serial rate: 0.0040 s per 10^6 numbers
  Required condition   : T_S(n) >= 1.50 * T_o(p)
  p =  2 (observed T_o = 0.3189 s) -> Estimated min n ≈ 120,637,345
  p =  4 (observed T_o = 0.5986 s) -> Estimated min n ≈ 226,480,618
  p =  8 (observed T_o = 1.1428 s) -> Estimated min n ≈ 432,365,003
  p = 16 (projected T_o = 2.1636 s) -> Estimated min n ≈ 818,559,266
--------------------------------------------------------------------------------------------------
```

---

## Visualizations

### Execution Time vs. Number of Processes ($p$)
![Execution Time vs p](figures/execution_time_vs_p.png)

### Speedup vs. Number of Processes ($p$)
![Speedup vs p](figures/speedup_vs_p.png)

### Parallel Efficiency vs. Number of Processes ($p$)
![Efficiency vs p](figures/efficiency_vs_p.png)

### Total Parallel Overhead ($T_o$) vs. Number of Processes ($p$)
![Total Overhead vs p](figures/overhead_vs_p.png)

### Combined Performance Dashboard
![Performance Dashboard](figures/dashboard.png)

---

## Performance Analysis

The experimental results across $n \in \{10^6, 10^7, 10^8\}$ clearly illustrate the interplay between computation granularity, inter-process communication (IPC) overhead, hardware concurrency limits, and Amdahl's Law.

**1. Sources of Parallel Overhead ($T_o$):**
In our `multiprocessing.Pool` implementation, the serial baseline computes base primes up to $\sqrt{n}$ and then sieves segments sequentially in-process. In the parallel version, the base-prime list and segment bounds must be serialized (pickled) and transmitted over OS pipes to each worker via `pool.map`, followed by result collection and barrier-like synchronization when `pool.map` waits for all workers to finish. For $n = 10^6$, the serial execution time is only $T_S = 0.0030\text{ s}$; consequently, IPC and task-dispatch overhead ($T_o = 0.0045\text{ s}$ at $p = 2$ up to $0.0553\text{ s}$ at $p = 8$) completely dominates the workload, causing slowdown ($S < 1$) as $p$ increases.

**2. Efficiency Trends and Problem Size Scaling:**
Parallel efficiency $E = S / p$ improves substantially as the problem size $n$ grows because the useful work scales as $\mathcal{O}(n \log \log n)$ while the base-prime broadcast scales only as $\mathcal{O}(\sqrt{n} / \log n)$. At $n = 10^7$, cache-warmth effects across worker processes yield super-linear speedup up to $p = 4$ ($S = 4.24$), before contention reduces efficiency to $E = 0.4076$ at $p = 8$. At $n = 10^8$ ($T_S = 0.3965\text{ s}$), parallel execution time drops monotonically from $0.6669\text{ s}$ ($p = 1$) to $0.3577\text{ s}$ ($p = 2$), $0.2488\text{ s}$ ($p = 4$), and $0.1924\text{ s}$ ($p = 8$), achieving $S = 2.0606$. However, efficiency steadily declines from $0.5542$ ($p = 2$) to $0.3984$ ($p = 4$) and $0.2576$ ($p = 8$) as total overhead $T_o$ rises from $0.3189\text{ s}$ to $1.1428\text{ s}$.

**3. Hardware Scalability Limits:**
The test machine has **4 physical cores** and **8 logical threads** (Hyper-Threading). Scaling from $p = 4$ to $p = 8$ cannot double arithmetic throughput because logical threads on the same physical core share execution pipelines, L1/L2 caches, and memory bandwidth. Since a segmented sieve is memory-bandwidth-sensitive when multiple processes stream through 256 KB segments concurrently, memory bus contention and Hyper-Threading limits cap the maximum speedup well below the ideal linear curve.

**4. Amdahl's Law and Serial Fraction ($f$):**
For $n = 10^8$, the experimentally determined serial fraction stabilizes around $f \approx 0.41\text{–}0.50$ at $p = 4$ and $p = 8$. By Amdahl's Law, $S_{\max} = 1 / f \approx 2.0\text{–}2.4$, which aligns closely with our observed peak speedup of $2.06\times$ at $p = 8$. Here, $f$ reflects both the inherently serial base-prime sieve up to $\sqrt{n}$ and the fixed `pool.map` IPC/synchronization cost. As shown by the isoefficiency estimate, maintaining $E \ge 0.6$ requires scaling $n$ to $\sim 2.26 \times 10^8$ at $p = 4$ and $\sim 4.32 \times 10^8$ at $p = 8$ so that parallel computation amortizes $T_o$.
