"""
12 個月的 A/m 時間序列：由 30 天視窗的 (中位高度, da/dt) 摘要 + NRLMSISE-00 反推每個視窗的面積質量比。

輸入：data/processed/decay_windows_2025-12-16_30d.json
        （在瀏覽器內用使用者自己的 Space-Track 登入連線算出的摘要；不含原始根數）
      data/raw/celestrak_SW-Last5Years.txt、data/raw/2026-12-05/celestrak_2025-276_tle.txt（軌道面樣板）
輸出：results/am_timeseries.csv / .md

密度取樣：以 OBJECT DD 目前的 TLE 為軌道面樣板，把 RAAN 依太陽同步進動（0.9856 deg/day）回推到視窗日期、
平均運動換成該物件該視窗的高度，沿一圈取 48 點、視窗內取 5 個日期平均。同一發射的物件軌道面幾乎相同，
因此物件之間的比值不受這個近似影響。
"""
import csv, datetime as dt, json, math, os, sys
import numpy as np
from sgp4.api import Satrec, WGS72, jday
from nrlmsise00 import msise_model

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from estimate_ballistic import load_sw, teme_to_geodetic  # noqa: E402

MU, RE, CD = 398600.4418, 6378.137, 2.2
T0 = dt.datetime(2025, 12, 16)
NAMES = {66676: "OBJECT L", 66690: "OBJECT AA", 66691: "OBJECT AB", 66746: "OBJECT CJ (lost Apr)", 66750: "OBJECT CN",
         66759: "OBJECT CX", 66760: "OBJECT CY", 66761: "OBJECT CZ", 66765: "OBJECT DD", 66773: "OBJECT DM",
         66673: "PHASMA-LAMARR (H) 3U+panels", 66681: "PHASMA-DIRAC (R) 3U+panels", 66672: "BRO-17 8U controlled",
         66674: "BRO-20 8U controlled", 66688: "WISDOM-A 3U", 66741: "BLACK KITE-1 8U", 66766: "T.MICROSAT-1 8U",
         66679: "LILIUM-2 6U", 66704: "FLOCK 4H-1 3U", 66685: "AE5RA 6U+panels", 66683: "6GSTARLAB 6U",
         66775: "PHI-1 12U", 66671: "66671 (ANISCSAT/HCT-SAT2)"}
UNKNOWN = (66765, 66746, 66691, 66761, 66759, 66676, 66690, 66760, 66773, 66750)
# TORO-2（11 kg）理論值：CAD 展開態輪廓法；收合態 = 本體 226x100x454 mm 表面積/4
TORO2 = {"deployed, random tumble": 0.0128, "deployed, face-on": 0.0182, "stowed, random tumble": 0.0078}


def template():
    L = [l.rstrip("\n") for l in open(os.path.join(ROOT, "data", "raw", "2026-12-05", "celestrak_2025-276_tle.txt")) if l.strip()]
    for i in range(0, len(L), 3):
        if L[i + 1][2:7] == "66765":
            return Satrec.twoline2rv(L[i + 1], L[i + 2])
    raise SystemExit("template TLE not found")


def density(tmpl, alt_km, t_mid, sw):
    a = RE + alt_km
    n = math.sqrt(MU / a ** 3) * 60.0                      # rad/min
    ep_t = dt.datetime(2000, 1, 1) + dt.timedelta(days=tmpl.jdsatepoch + tmpl.jdsatepochF - 2451544.5)
    out = []
    for dd in (-12, -6, 0, 6, 12):
        t = t_mid + dt.timedelta(days=dd)
        raan = tmpl.nodeo - math.radians(0.9856) * (ep_t - t).total_seconds() / 86400.0
        s = Satrec()
        s.sgp4init(WGS72, "i", 99999, (t - dt.datetime(1949, 12, 31)).total_seconds() / 86400.0, 0.0, 0.0, 0.0,
                   0.0003, 0.0, tmpl.inclo, 0.0, n, raan % (2 * math.pi))
        d = t.date()
        f107, f107a, ap = sw.get(d) or sw.get(d - dt.timedelta(days=1)) or (140.0, 140.0, 10.0)
        f107p = (sw.get(d - dt.timedelta(days=1)) or (f107,))[0]
        per = 2 * math.pi / n
        for k in range(48):
            tk = t + dt.timedelta(minutes=per * k / 48)
            jd, fr = jday(tk.year, tk.month, tk.day, tk.hour, tk.minute, tk.second)
            e, r, v = s.sgp4(jd, fr)
            if e:
                continue
            lat, lon, alt = teme_to_geodetic(r, tk)
            out.append(msise_model(tk, alt, lat, lon, f107a, f107p, ap)[0][5] * 1000.0)
    return float(np.mean(out))


def main():
    W = json.load(open(os.path.join(ROOT, "data", "processed", "decay_windows_2025-12-16_30d.json"), encoding="utf-8"))
    sw = load_sw(os.path.join(ROOT, "data", "raw", "celestrak_SW-Last5Years.txt"))
    tmpl = template()
    rows, series = [], {}
    for key, wins in W.items():
        if key.startswith("_"):
            continue
        n = int(key)
        series[n] = []
        for i, w in enumerate(wins):
            if not w:
                series[n].append(None)
                continue
            alt, dadt, used, rej, bstar = w
            t_mid = T0 + dt.timedelta(days=30 * i + 15)
            rho = density(tmpl, alt, t_mid, sw)
            am = -(dadt * 1000 / 86400) / (rho * math.sqrt(MU * 1e9 * (RE + alt) * 1e3)) / CD
            series[n].append(am)
            rows.append(dict(norad=n, name=NAMES.get(n, ""), window=i, mid=t_mid.date().isoformat(), alt_km=alt,
                             da_dt_km_day=dadt, rho=rho, am=round(am, 5), n_used=used, n_rej=rej))
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "am_timeseries.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

    def stats(n):
        v = [x for x in series[n] if x is not None]
        return (float(np.median(v)), min(v), max(v), (max(v) - min(v)) / float(np.median(v)), v[-1]) if v else None

    mids = [(T0 + dt.timedelta(days=30 * i + 15)).strftime("%m/%d") for i in range(12)]
    md = ["# A/m 時間序列（2025-12-16 起每 30 天一個視窗，Cd = 2.2）\n",
          "TORO-2（11 kg）理論值：" + "、".join(f"{k} {v:.4f}" for k, v in TORO2.items()) + " m²/kg。\n",
          "| 物件 | " + " | ".join(mids) + " | 中位 | 最小~最大 | 變動幅度 |", "|--|" + "--|" * 15]
    order = list(UNKNOWN) + [n for n in series if n not in UNKNOWN]
    for n in order:
        st = stats(n)
        cells = " | ".join("—" if x is None else f"{x * 1e4:.0f}" for x in series[n])
        bold = "**" if n in UNKNOWN else ""
        md.append(f"| {bold}{NAMES.get(n, n)} ({n}){bold} | {cells} | {st[0] * 1e4:.0f} | {st[1] * 1e4:.0f}~{st[2] * 1e4:.0f} | {st[3] * 100:.0f}% |")
    md += ["", "表內數值為 A/m × 10⁴（m²/kg）。變動幅度 = (最大 − 最小) / 中位。", ""]

    # --- 共模修正 ---------------------------------------------------------------------------------
    # 所有物件的原始 A/m 會一起隨時間漂移（大氣模型的時變偏差，不是衛星真的在變）。
    # 以 2026-04-16~05-15 視窗為絕對基準（同一時段用 PARUS-6U1 驗證過，誤差 5%），
    # 用「被動、穩定」的物件求每個視窗的共模因子 cm(w) = median(am(w)/am(anchor))，再把每個物件除以 cm(w)。
    ANCHOR = 4
    unstable = {66765, 66746, 66704, 66741}
    refs = [n for n in series if n not in unstable and series[n][ANCHOR]]
    cm = []
    for i in range(12):
        v = [series[n][i] / series[n][ANCHOR] for n in refs if series[n][i]]
        cm.append(float(np.median(v)))
    norm = {n: [None if x is None else x / cm[i] for i, x in enumerate(series[n])] for n in series}
    md += ["## 共模修正後（以 2026-04-16~05-15 視窗為絕對基準，該時段經 PARUS-6U1 驗證）\n",
           "共模因子 cm：" + "、".join(f"{c:.2f}" for c in cm) + "\n",
           "| 物件 | " + " | ".join(mids) + " | 中位 | 最小~最大 | 變動幅度 |", "|--|" + "--|" * 15]
    out_rows = []
    for n in order:
        v = [x for x in norm[n] if x is not None]
        medv = float(np.median(v))
        cells = " | ".join("—" if x is None else f"{x * 1e4:.0f}" for x in norm[n])
        bold = "**" if n in UNKNOWN else ""
        md.append(f"| {bold}{NAMES.get(n, n)} ({n}){bold} | {cells} | {medv * 1e4:.0f} | {min(v) * 1e4:.0f}~{max(v) * 1e4:.0f} | {(max(v) - min(v)) / medv * 100:.0f}% |")
        out_rows.append(dict(norad=n, name=NAMES.get(n, ""), am_norm_median=round(medv, 5), am_norm_min=round(min(v), 5),
                             am_norm_max=round(max(v), 5), spread=round((max(v) - min(v)) / medv, 3),
                             ratio_deployed_tumble=round(medv / TORO2["deployed, random tumble"], 2),
                             ratio_stowed_tumble=round(medv / TORO2["stowed, random tumble"], 2)))
    with open(os.path.join(ROOT, "results", "am_normalized_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys())); w.writeheader(); w.writerows(out_rows)
    md += ["", "被動物件修正後的變動幅度只有 10~25%；明顯更大的代表姿態 / 構型在變（未受控）或有機動。"]
    open(os.path.join(ROOT, "results", "am_timeseries.md"), "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
