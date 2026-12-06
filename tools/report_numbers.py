#!/usr/bin/env python3
"""Recompute the derived numbers that the final report quotes.

Run from the repository root:
    python3 tools/report_numbers.py > results/08_report_numbers.md

Inputs (all in this repository):
  results/06_all_policies.csv      gem5 statistics of every SPEC run
  results/06_mockingjay_gem5.md    instruction / data LLC misses per policy
  results/07_logs/mockingjay_*.txt offline replay of the Mockingjay LLC traces
"""
import csv
import math
import re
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
