#!/usr/bin/env python3
"""Recompute the derived numbers that the final report quotes.

Run from the repository root:
    python3 tools/report_numbers.py > results/08_report_numbers.md

Inputs (all in this repository):
  results/06_all_policies.csv      gem5 statistics of every SPEC run
  results/06_mockingjay_gem5.md    instruction / data LLC misses per policy
  results/07_logs/mockingjay_*.txt offline replay of the Mockingjay LLC traces
  results/07_micro.csv             gem5 microbenchmark runs (6 and 20 passes)
  tools/mockingjay_ref.py          OPT on the microbenchmark streams (about a minute)

Differences and estimates are computed from unrounded values, as the report
states, so they can differ by 0.1 from arithmetic on its rounded tables.
"""
import csv
import math
import re
import sys
from collections import defaultdict

LINE = 64  # bytes per cache line

print("# 期末報告引用的推算數字（`tools/report_numbers.py` 產生）\n")
print("所有數字都由 repo 內的資料算出。括號內是報告中的位置。\n")

# --- gem5 statistics -------------------------------------------------------
rows = list(csv.DictReader(open("results/06_all_policies.csv")))
by = {(r["llc"], r["bench"], r["policy"]): r for r in rows}

print("## 1. 2 MB 時六個測項的幾何平均 IPC speedup（VII，Comparison with the papers）\n")
print("| 策略 | 幾何平均 IPC speedup |")
print("|---|---|")
policies = sorted({r["policy"] for r in rows if r["policy"] != "LRU"})
for p in policies:
    s = [float(r["speedup"]) for r in rows if r["llc"] == "2MB" and r["policy"] == p]
    g = math.exp(sum(map(math.log, s)) / len(s)) - 1
    print(f"| {p} | {100 * g:+.2f}%（{len(s)} 個測項） |")

print("\n## 2. 各策略之間 LLC 存取數的最大差距（V，Offline trace analysis）\n")
spread = defaultdict(list)
for r in rows:
    spread[(r["llc"], r["bench"])].append(int(r["llc_accesses"]))
worst = max((max(v) / min(v) - 1, k) for k, v in spread.items())
print(f"最大差距 {100 * worst[0]:.3f}%（{worst[1][1]}，{worst[1][0]}），所以報告寫「less than 0.4%」。\n")

print("## 3. mcf 2 MB 的 BRRIP（VII，mcf）\n")
b = by[("2MB", "605.mcf_s", "BRRIP")]
print(f"misses removed {float(b['miss_red_%']):+.1f}%，IPC speedup {100 * (float(b['speedup']) - 1):+.1f}%\n")

# --- instruction / data misses ---------------------------------------------
print("## 4. xalancbmk 2 MB：Mockingjay 比 Hawkeye 少的 miss 中，資料行占多少（VII，xalancbmk）\n")
md = open("results/06_mockingjay_gem5.md").read()
m = re.search(r"\| xalancbmk \| 2 MB \| ([\d, /]+) \| ([\d, /]+) \|", md)
inst = [int(x.replace(",", "")) for x in m.group(1).split("/")]
data = [int(x.replace(",", "")) for x in m.group(2).split("/")]
# column order in 06_mockingjay_gem5.md: LRU / Hawkeye / HawkeyeI / Mockingjay / MockingjayI
d_data = data[1] - data[3]
d_all = (data[1] + inst[1]) - (data[3] + inst[3])
print(f"Hawkeye − Mockingjay：資料 miss 差 {d_data:,}，全部 miss 差 {d_all:,}，資料占 {100 * d_data / d_all:.1f}%\n")

# --- offline replay of the LLC traces ---------------------------------------
print("## 5. 離線模型：LRU、OPT 與 first use（VIII-A、Table IV）\n")
print("| trace | 量測區 demand 存取 | 不同的行 / LLC 行數 | 不同的行（MiB） | first use | LRU miss | first use 占 LRU miss | OPT miss | OPT 少的 miss | LRU 在重用存取上的 miss | OPT 在重用存取上的 miss |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
traces = ["mcf1MB", "mcf", "mcf4MB", "xalancbmk", "xalancbmk4MB", "xz", "gcc", "omnetpp", "deepsjeng"]
for name in traces:
    t = open(f"results/07_logs/mockingjay_{name}.txt").read()
    acc = int(re.search(r"measured demand accesses: trace (\d+)", t).group(1))
    lines, cap, first = map(int, re.search(
        r"lines in the trace (\d+) \(the LLC holds (\d+)\); measured accesses that are a line's first use in the trace (\d+)", t).groups())
    lru = int(re.search(r"LRU \(\+ writebacks, notices\)\s+(\d+)", t).group(1))
    opt = int(re.search(r"OPT \(demand only\)\s+(\d+)", t).group(1))
    print(f"| {name} | {acc:,} | {lines / cap:.1f}× | {lines * LINE / 2**20:.2f} | {first:,} | {lru:,} | "
          f"{100 * first / lru:.2f}% | {opt:,} | {100 * (1 - opt / lru):.2f}% | {lru - first:,} / {acc - first:,} | {opt - first:,} |")
print("\nmcf 1/2/4 MB 檔名是 mcf1MB / mcf / mcf4MB；xalancbmk 4 MB 的模型快取沒有填滿，報告不列。\n")

t = open("results/07_logs/mockingjay_omnetpp.txt").read()
acc = int(re.search(r"measured demand accesses: trace (\d+)", t).group(1))
first = int(re.search(r"first use in the trace (\d+)", t).group(1))
lru = int(re.search(r"LRU \(\+ writebacks, notices\)\s+(\d+)", t).group(1))
opt = int(re.search(r"OPT \(demand only\)\s+(\d+)", t).group(1))
print("omnetpp 2 MB（VIII-A）：")
print(f"- 存取曾出現過的行：{acc - first:,} 次（約 {(acc - first) / 1e6:.2f} million）")
print(f"- LRU 在這些存取上 miss {lru - first:,} 次，OPT 避免其中 {(lru - first) - (opt - first):,} 次")
print(f"- LRU 命中 {acc - lru:,} 次；policy 最多能少 {lru - first:,} 次 miss，即 LRU miss 的 {100 * (lru - first) / lru:.2f}%\n")

print("## 6. 真正 bypass 能省下的 miss（VIII-E、Table VI）\n")
print("| trace | 省下的 miss | 占不 bypass 的 miss |")
print("|---|---|---|")
for name in traces:
    t = open(f"results/07_logs/mockingjay_{name}.txt").read()
    n, pct = re.search(r"true bypass removes (-?\d+) misses \((-?[\d.]+)% of the no-bypass misses\)", t).groups()
    print(f"| {name} | {int(n):,} | {float(pct):.2f}% |")

# --- estimate with bypassing (Table VI), from unrounded values --------------
print("\n## 7. 有 bypass 時的估計（Table VI，用未四捨五入的值）\n")
print("| 測項 | gem5 Mockingjay 相對 LRU | bypass 省下的 miss | 估計值 = 1 − (1 − 前者)(1 − 後者) |")
print("|---|---|---|---|")
for llc, bench, name in [("1MB", "605.mcf_s", "mcf1MB"), ("2MB", "605.mcf_s", "mcf"), ("4MB", "605.mcf_s", "mcf4MB"),
                         ("2MB", "623.xalancbmk_s", "xalancbmk"), ("2MB", "620.omnetpp_s", "omnetpp")]:
    r = 1 - int(by[(llc, bench, "Mockingjay")]["llc_misses"]) / int(by[(llc, bench, "LRU")]["llc_misses"])
    t = open(f"results/07_logs/mockingjay_{name}.txt").read()
    s = float(re.search(r"true bypass removes -?\d+ misses \((-?[\d.]+)% of", t).group(1)) / 100
    print(f"| {name} | {100 * r:+.3f}% | {100 * s:+.2f}% | {100 * (1 - (1 - r) * (1 - s)):+.3f}% |")

# --- microbenchmarks (Section VI, Tables I and II) --------------------------
print("\n## 8. 微基準（VI、Table I、Table II）\n")
micro = {(r["passes"], r["pattern"], r["policy"]): r for r in csv.DictReader(open("results/07_micro.csv"))}
rate = lambda n, pat, pol: float(micro[(n, pat, pol)]["miss_rate_%"])
sys.path.insert(0, "tools")
import mockingjay_ref as mref
opt = {}
for n in ("6", "20"):
    for pat in ("thrash", "mix"):
        st = mref.micro_stream(pat, int(n))
        ss = [((a >> 6) & 2047, a >> 6) for a, _ in st]
        opt[(n, pat)] = 100 * (1 - sum(mref.belady_hits(ss, 16)) / len(st))
print("| 輪數 | 測項 | OPT（模型） | Hawkeye | Mockingjay | BRRIP | Mockingjay − Hawkeye | Hawkeye − OPT | BRRIP − OPT |")
print("|---|---|---|---|---|---|---|---|---|")
for n in ("6", "20"):
    for pat in ("thrash", "mix"):
        h, mj, b = rate(n, pat, "Hawkeye"), rate(n, pat, "Mockingjay"), rate(n, pat, "BRRIP")
        o = opt[(n, pat)]
        print(f"| {n} | {pat} | {o:.3f}% | {h:.3f}% | {mj:.3f}% | {b:.3f}% | {mj - h:.2f} | {h - o:.2f} | {b - o:.2f} |")
acc = lambda pol: sum(int(micro[("6", pat, pol)]["llc_accesses"]) for pat in ("fit", "thrash", "mix"))
print(f"\nTable I 的 6 輪 LLC demand 存取：Hawkeye 三個加總 {acc('Hawkeye'):,}，Mockingjay 三個加總 {acc('Mockingjay'):,}。")
print("兩個策略是分開的 gem5 run，thrash 差 1 次、mix 差 8 次，fit 相同。")
