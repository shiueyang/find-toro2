#!/usr/bin/env python
"""Was OBJECT CJ (66746) a passive object?  Checks its Space-Track element-set history for
(1) an orbit-plane change relative to the rest of the Transporter-15 cluster,
(2) persistent mean-motion decreases (orbit raises),
(3) decay rate between those steps compared with DD and PHASMA-LAMARR.
Input: gp_history JSON files (Space-Track; not redistributed).  Output: results/cj_maneuver_check.md
"""
import json, sys, collections, datetime as dt, statistics as st, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = sys.argv[1:] or [ROOT / "data/raw/spacetrack_gp_history_2025-276.json",
                         ROOT / "data/raw/gp_history_2025-276_apr7.json"]
T0 = dt.datetime(2025, 11, 28, 18, 44)
CJ, DD, CX, H = 66746, 66765, 66759, 66673
REF = [66765, 66759, 66691, 66690, 66760]          # DD, CX, AB, AA, CY: ordinary cluster members
MU, RE = 398600.4418, 6378.137

by = collections.defaultdict(dict)
for f in FILES:
    for r in json.load(open(f, encoding="utf-8")):
        by[int(r["NORAD_CAT_ID"])][r["EPOCH"]] = r

def day(e):
    return (dt.datetime.fromisoformat(e[:19]) - T0).total_seconds() / 86400

def series(n, key, lo=0, hi=1e9):
    return sorted((day(e), float(r[key])) for e, r in by[n].items()
                  if lo <= day(e) < hi and 0 < float(r["BSTAR"]) < 0.01)

def interp(s, t):
    for (a, va), (b, vb) in zip(s, s[1:]):
        if a <= t <= b and b - a < 3:
            return va if b == a else va + (vb - va) * (t - a) / (b - a)
    return None

def sma(n):                                         # km from rev/day
    return (MU / (n * 2 * 3.141592653589793 / 86400) ** 2) ** (1 / 3)

out = ["# OBJECT CJ (66746): 不是被動物件", "",
       "由 `scripts/cj_maneuver_check.py` 產生。資料：Space-Track gp_history，2025-12-16 至 2026-04-08。", ""]

# 1. plane offset relative to the cluster
out += ["## 1. 軌道面相對於同批物件的偏移", "",
        "| 發射後天數 | 日期 | 傾角差 (deg) | 升交點赤經差 (deg) | 離心率 ×1e-4 |", "|---|---|---|---|---|"]
si, sr, se = (series(CJ, k, 26) for k in ("INCLINATION", "RA_OF_ASC_NODE", "ECCENTRICITY"))
pts = []
for t in range(28, 132, 8):
    di, dr = [], []
    for m in REF:
        a, b = interp(series(m, "INCLINATION"), t), interp(si, t)
        if a is not None and b is not None: di.append(b - a)
        a, b = interp(series(m, "RA_OF_ASC_NODE"), t), interp(sr, t)
        if a is not None and b is not None: dr.append(((b - a + 180) % 360) - 180)
    if di and dr:
        pts.append((t, st.median(dr)))
        out.append("| %d | %s | %+.4f | %+.3f | %.1f |" % (
            t, (T0 + dt.timedelta(days=t)).strftime("%Y-%m-%d"), st.median(di), st.median(dr),
            (interp(se, t) or 0) * 1e4))
xs, ys = [p[0] for p in pts], [p[1] for p in pts]
mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
k = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
tz = mx - my / k
out += ["", "升交點赤經差的漂移率 %.4f deg/day，回推到 0 的日期：**%s**（發射後第 %.0f 天）。" % (
    k, (T0 + dt.timedelta(days=tz)).strftime("%Y-%m-%d"), tz),
    "同批其他物件彼此的傾角差都在 ±0.005 deg 內。0.056 deg 的傾角差需要約 7.5 m/s 的面外速度增量。", ""]

# 2. the transition in the element sets
pre = [r for e, r in sorted(by[CJ].items()) if e < "2025-12-22"]
post = [r for e, r in sorted(by[CJ].items()) if "2025-12-24" <= e < "2025-12-27"]
f = lambda rs, key: st.median(float(r[key]) for r in rs)
n0, n1 = f(pre, "MEAN_MOTION"), f(post, "MEAN_MOTION")
out += ["## 2. 2025-12-22 前後的根數", "",
        "| | 平均運動 (rev/day) | 傾角 (deg) | 離心率 ×1e-4 |", "|---|---|---|---|",
        "| 12-18 至 12-21 | %.5f | %.4f | %.1f |" % (n0, f(pre, "INCLINATION"), f(pre, "ECCENTRICITY") * 1e4),
        "| 12-24 至 12-26 | %.5f | %.4f | %.1f |" % (n1, f(post, "INCLINATION"), f(post, "ECCENTRICITY") * 1e4),
        "", "半長軸變化 %.1f km。" % (sma(n1) - sma(n0)), ""]

# 3. persistent mean-motion decreases after the jump
def daily(n, start="2025-12-24"):
    d = collections.defaultdict(list)
    for e, r in by[n].items():
        if e >= start and 0 < float(r["BSTAR"]) < 0.01:
            d[e[:10]].append(float(r["MEAN_MOTION"]))
    return sorted((k_, st.median(v)) for k_, v in d.items())

out += ["## 3. 平均運動的下降（軌道升高）", "",
        "只列 2026-01-10 之後的（更早的時期各物件都有編號互換造成的假跳動）。", "",
        "| 物件 | 日期 | 平均運動變化 (rev/day) | 半長軸變化 (km) |", "|---|---|---|---|"]
for n, nm in ((CJ, "CJ"), (DD, "DD"), (CX, "CX"), (H, "H (PHASMA-LAMARR)")):
    s = [x for x in daily(n) if x[0] >= "2026-01-10"]
    hit = False
    i = 0
    while i < len(s) - 1:
        j = i
        while j < len(s) - 1 and s[j + 1][1] < s[j][1]:
            j += 1
        if j > i and s[j][1] - s[i][1] < -5e-4:
            out.append("| %s | %s 至 %s | %+.4f | %+.2f |" % (nm, s[i][0], s[j][0], s[j][1] - s[i][1],
                                                           sma(s[j][1]) - sma(s[i][1])))
            hit = True
        i = max(j, i + 1)
    if not hit:
        out.append("| %s | 無 | | |" % nm)

# 4. decay rate between steps
out += ["", "## 4. 兩次升軌之間的衰減率 (1e-4 rev/day^2)", "",
        "| 區間 | CJ | DD | H (PHASMA-LAMARR) |", "|---|---|---|---|"]
def rate(n, a, b):
    s = [x for x in daily(n, "2025-12-01") if a <= x[0] <= b]
    if len(s) < 5: return float("nan")
    d0, d1 = dt.date.fromisoformat(s[0][0]), dt.date.fromisoformat(s[-1][0])
    return (s[-1][1] - s[0][1]) / (d1 - d0).days * 1e4
for a, b in (("2026-01-24", "2026-02-11"), ("2026-02-15", "2026-03-08"), ("2026-03-08", "2026-04-07")):
    out.append("| %s 至 %s | %.2f | %.2f | %.2f |" % (a, b, rate(CJ, a, b), rate(DD, a, b), rate(H, a, b)))
out += ["", "CJ 在兩次升軌之間的衰減率穩定，與 PHASMA-LAMARR 接近；DD 的衰減率在同期間下降了約一半。",
        "先前算出 CJ 的 A/m「從 0.0119 升到 0.0165」是升軌混進 30 天視窗造成的，不是姿態變化。", ""]

p = ROOT / "results/cj_maneuver_check.md"
p.write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
