# find-toro2 — identifying TORO-2 among the Transporter-15 unknown objects

*中文版：[README.zh-TW.md](README.zh-TW.md)*

TORO-2 (Pyras / TASA, 8U CubeSat, ~11 kg, solar panels deployed) was launched on SpaceX **Transporter-15** on
2025-11-28 18:44 UTC (COSPAR 2025-276, Vandenberg SLC-4E, ~510 km SSO). No beacon has been received since separation.
Working hypothesis: the spacecraft is intact and in orbit but never powered its beacon on. This project asks which of the
still-unidentified catalog objects from that launch (`TRANSPORTER-15 OBJECT xx`) is TORO-2, so that ground stations can
track it blind and attempt to command it.

## Status (2026-12-05 re-search)

- **OBJECT DD (66765) remains the primary candidate.** Its 12-month, common-mode-corrected A/m median is 0.0134 m2/kg, 1.05x
  the TORO-2 deployed-tumbling theory (0.0128), and it is the only unnamed object whose A/m changes over time (0.0103-0.0153).
  SatNOGS has had TORO-2 follow DD since 2026-09-17 with no TORO-2 signal so far (four observations vetted "good" on
  2026-11-20 are NasbSat-1 at 401.600 MHz, shown by a Doppler fit).
- **New first backup: OBJECT CX (66759)**, a steady 0.0074 = 0.95x TORO-2 with panels stowed (0.0078), and it has no twin. Panel deployment is automatic at separation and does not need the OBC (confirmed 2026-12-06), so CX only fits if the deployment mechanism failed.
- Then AA, CY, DM, CN (four near-identical objects: CTC-1 x3 plus one), and last AB, CZ (TRYAD pair) and L (WISDOM-B).
  CJ is ruled out: it belongs to the Turkish orbital-tug mission FGN-TUG-S01 (plane change in December 2025; see docs/method.md section 11).
- Absolute A/m values computed earlier in the Dec-Jan window were about 1.5x too high; the anchor is now the Apr-May window
  validated on PARUS-6U1. See [docs/method.md section 10](docs/method.md).
- Of these nine TLEs only DD is used in SatNOGS (by TORO-2 itself). OBJECT H / R are the PHASMA pair (section 9).
- Ground-station handoff (goal: switch the beacon on): [docs/handoff_ground_station.md](docs/handoff_ground_station.md) (Traditional Chinese).

Candidate TLEs: [results/toro2_candidate_tles.txt](results/toro2_candidate_tles.txt). A/m series: [results/am_timeseries.md](results/am_timeseries.md).
Pass tables: [results/stk/pass_schedule.csv](results/stk/pass_schedule.csv) (R01 = DD, R02 = CX, ...).

## Daily update

```bash
python scripts/fetch_data.py            # Celestrak TLE / SATCAT / GCAT
python scripts/analyze_candidates.py    # re-rank, write candidate TLEs and STK .tce files
python scripts/stk_build_scenario.py    # build/refresh the FindTORO2 scenario in a running STK 10, 7-day pass tables
```

Optional, needs your own Space-Track account (credentials are read from `SPACETRACK_USER` / `SPACETRACK_PASS`
environment variables and never stored):

```bash
python scripts/fetch_spacetrack_history.py          # element-set history for 2025-276
python scripts/estimate_ballistic.py                # A/m of every object via decay rate + NRLMSISE-00
python scripts/analyze_deployment_order.py          # phase back-extrapolation (inconclusive here, kept for reference)
python scripts/projected_area.py <deployed.stl> --mass 11   # tumbling-average projected area from a CAD mesh
python scripts/spacetrack_query.py "class/satcat/NORAD_CAT_ID/66746"   # ad-hoc Space-Track query
```

`analyze_candidates.py` folds `results/ballistic_estimate.csv` into the score when it exists and excludes objects listed in
`data/identifications.json`.

Requirements: Python 3.10+, `pip install -r requirements.txt` (plus `nrlmsise00`, `trimesh` for the optional steps),
STK 10 running with Connect on TCP 5001 for the pass schedule. FreeCAD 1.1 was used headless to convert STEP to STL.

## Notes on data

- Celestrak and GCAT data are included in `data/raw/`. GCAT is © Jonathan McDowell, used with attribution.
- Space-Track element-set history is **not** redistributed here (Space-Track user agreement); fetch it with your own account.
- Script comments, console output and the generated result files are in Traditional Chinese; the analysis is documented in
  English in [docs/method.md](docs/method.md).

## Layout
```
data/raw/            Celestrak TLE / SATCAT, GCAT catalog slices, space-weather file
data/processed/      .tce files for STK ImportTLEFile (candidates R01.., 8U reference set)
data/identifications.json   RF-confirmed identifications (SatNOGS) that override GCAT
scripts/             fetch, analysis, STK automation, Space-Track, ballistic and CAD tools
results/             rankings, candidate TLEs, A/m estimates, STK pass reports (results/stk/)
docs/                method (EN / zh-TW), superseded OBJECT H evidence summary (EN / zh-TW)
```

## Timeline
- [x] Data collection, ranking, STK pass schedules, candidate TLEs
- [x] Space-Track history: phase method inconclusive; decay-rate / A/m analysis
- [x] A/m method validated on PARUS-6U1; CAD-based projected area for TORO-2
- [x] 2026-09-16: SatNOGS identifies H = PHASMA-LAMARR, R = PHASMA-DIRAC; candidate changed to DD (alternative CJ)
- [x] 2026-12-06: CJ ruled out (an object of the FGN-TUG-S01 mission)
- [ ] Ground-station handshake probing of DD and CX
