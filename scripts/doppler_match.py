"""
ikhnos 式的都卜勒比對：SatNOGS 瀑布圖是以「被追蹤物件」的 TLE 做過都卜勒修正的，
其他衛星的訊號會在圖上畫出一條殘差曲線  f_res(t) = f_src*(1 - rr_src/c) - f_obs*(1 - rr_trk/c) 。
給定瀑布圖上量到的突發訊號點 (t, kHz)，對候選衛星清單逐一計算殘差曲線，
把發射頻率偏移當作唯一自由參數做最小平方，列出 RMS，RMS 最小者即訊號來源。

用法：python scripts/doppler_match.py   （觀測點與 TLE 寫在檔案內 / data/raw/2026-12-05/tles_2026-11-20.txt）
"""
import math, datetime as dt, sys, os
import numpy as np
from sgp4.api import Satrec, jday
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = 299792.458; F_OBS = 401.580e6; WE = 7.2921150e-5

def gmst(jd_ut1):
    T = (jd_ut1 - 2451545.0) / 36525.0
    g = 67310.54841 + (876600 * 3600 + 8640184.812866) * T + 0.093104 * T**2 - 6.2e-6 * T**3
    return math.radians((g % 86400) / 240.0)

def station_teme(lat, lon, alt_m, jd):
    a, f = 6378.137, 1 / 298.257223563; e2 = f * (2 - f)
    la, lo = math.radians(lat), math.radians(lon); N = a / math.sqrt(1 - e2 * math.sin(la)**2); h = alt_m / 1000
    th = gmst(jd) + lo
    r = np.array([(N + h) * math.cos(la) * math.cos(th), (N + h) * math.cos(la) * math.sin(th), (N * (1 - e2) + h) * math.sin(la)])
    v = np.array([-WE * r[1], WE * r[0], 0.0])
    return r, v

def range_rate(sat, st, t):
    jd, fr = jday(t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6)
    e, r, v = sat.sgp4(jd, fr)
    rs, vs = station_teme(*st, jd + fr)
    d = np.array(r) - rs; rng = np.linalg.norm(d)
    el = math.degrees(math.asin(np.dot(d, rs) / rng / np.linalg.norm(rs)))
    return float(np.dot(d, np.array(v) - vs) / rng), el

def load(path):
    L = [l.rstrip("\n") for l in open(path, encoding="utf-8") if l.strip()]
    return {L[i].strip(): Satrec.twoline2rv(L[i + 1], L[i + 2]) for i in range(0, len(L), 3)}

OBS = [  # (label, station lat, lon, alt m, start UTC, [(t s, residual kHz), ...]) — points read off the SatNOGS waterfalls
    ("15498035 Jim UHF", 33.797628, -79.159123, 13, dt.datetime(2026, 11, 20, 16, 2, 17),
     [(33, 2.5), (68, 3.5), (103, 6.0), (138, 10.5), (173, 15.0)]),
    ("15481733 VE2DSK", 45.651, -73.564, 45, dt.datetime(2026, 11, 20, 2, 58, 0),
     [(30, 18.5), (65, 16.5), (100, 12.5), (137, 7.5), (172, 4.5), (207, 3.5), (277, 4.5)]),
    ("15481757 KH6DAD", 21.357, -158.035, 145, dt.datetime(2026, 11, 20, 9, 8, 57),
     [(20, 16.0), (55, 12.7), (90, 9.0), (125, 6.0), (160, 4.5), (195, 4.0), (230, 4.5), (265, 6.0)]),
]

def main():
    sats = load(os.path.join(ROOT, "data", "raw", "2026-12-05", "tles_2026-11-20.txt"))
    trk = sats["OBJECT DD"]
    res = {}
    for name, sat in sats.items():
        if name == "OBJECT DD":
            continue
        # one common transmit-frequency offset for all three observations
        A, B, els = [], [], []
        for lab, la, lo, al, t0, pts in OBS:
            for t, k in pts:
                T = t0 + dt.timedelta(seconds=t)
                rrs, el = range_rate(sat, (la, lo, al), T); rrt, _ = range_rate(trk, (la, lo, al), T)
                # f_res = (F_OBS+df)(1-rrs/c) - F_OBS(1-rrt/c)  ~=  df + F_OBS*(rrt-rrs)/c
                A.append(F_OBS * (rrt - rrs) / C / 1e3); B.append(k); els.append(el)
        A, B = np.array(A), np.array(B); df = float(np.mean(B - A)); rms = float(np.sqrt(np.mean((B - A - df) ** 2)))
        res[name] = (rms, df, min(els), max(els))
    print(f"{'candidate source':32s} {'RMS kHz':>8s} {'fitted TX freq MHz':>19s} {'elevation range deg':>20s}")
    for name, (rms, df, e0, e1) in sorted(res.items(), key=lambda kv: kv[1][0]):
        print(f"{name:32s} {rms:8.2f} {(F_OBS + df * 1e3) / 1e6:19.4f} {e0:9.1f} .. {e1:5.1f}")

if __name__ == "__main__":
    main()
