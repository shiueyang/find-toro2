# Method: finding TORO-2 among the Transporter-15 unidentified objects

*中文版：[method.zh-TW.md](method.zh-TW.md)*

## 1. Background and assumptions

- **TORO-2** (Pyras Technology / TASA, "TORO-8U-1", 8U CubeSat, ~11 kg) launched on SpaceX Transporter-15 on
  2025-11-28 18:44 UTC from Vandenberg SLC-4E, COSPAR **2025-276**, into a ~510 km, 97.4° sun-synchronous orbit.
- Per the SpaceX deployment timeline TORO-2 was the **first of 140 payloads to separate** (GCAT separation time
  19:39:09 UTC, T+55 min; Spaceflight Now: "deployment began with the Toro2 spacecraft a little more than 54 minutes after liftoff").
- No beacon has been received since separation. Working hypothesis: the spacecraft is intact and in orbit, but the
  OBC/beacon never started or attitude was never established. Goal: find its entry among the unidentified objects in
  the 18 SDS catalog and obtain a TLE for blind tracking.

## 2. Data sources

| Source | Use | Access |
|--|--|--|
| Celestrak GP `INTDES=2025-276` | Latest TLEs for all 122 objects still tracked | celestrak.org times out from the lab network; the fetch script falls back to the r.jina.ai read-only proxy |
| Celestrak SATCAT | Names, owners, decay status | same |
| GCAT (Jonathan McDowell, planet4589.org) | **Separation time**, mass, dimensions, and his identification of unknown objects | satcat.tsv / psatcat.tsv, filtered to 2025-276 |
| Space-Track gp_history | Element-set history from 2025-12-18 (first public elsets) | **user's own account**, credentials from environment variables; not redistributed |
| Celestrak SW-Last5Years.txt | Daily F10.7 / Ap for NRLMSISE-00 | via proxy |

## 3. The unidentified objects

Celestrak lists 11 `TRANSPORTER-15 OBJECT xx` entries still with TLEs (H, L, R, AA, AB, CN, CX, CY, CZ, DD, DM).
OBJECT CJ has had no new TLE since 2026-04 (decayed or untracked).

## 4. Ranking logic (`scripts/analyze_candidates.py`)

Five components, each 0–1, weighted:

| Component | Weight | Content |
|--|--|--|
| A Size class | 0.20 | GCAT mass/dimensions in the 8U/16U class. Only H (15 kg nominal) and CTC-1 A/B/C (21 kg) qualify; others are 1U/3U/6U. Note: for unidentified objects the GCAT mass follows the *assigned name*, so this is weak evidence and weighted low. |
| B GCAT identification | 0.30 | McDowell lists 2025-276H as TORO2 (with a `?` tentative flag). |
| C B* relative to class | 0.10 | TLE B* relative to identified 8U objects; H is ~2.5–3× the median. |
| D Separation timing | 0.05 | Time offset from TORO-2's separation; real verification needs history (§6). |
| E Derived A/m vs. TORO-2 spec | 0.35 | From `results/ballistic_estimate.csv` (§7). Accepted band: [0.8 × CAD tumbling mean, 1.25 × CAD largest-face] = [0.0102, 0.0227] m²/kg. |

Result: **OBJECT H / NORAD 66673 / 2025-276H** scores 1.0; the rest ≤ 0.575. See `results/candidates_ranked.md`.

## 5. STK 10 scenario (`scripts/stk_build_scenario.py`)

Automated through STK Connect (TCP 5001), no pywin32 needed:

1. Create or reuse scenario `FindTORO2`, analysis period = now + 7 days.
2. Ground stations `NTUT` (25.04295°N, 121.53612°E, 50 m) and `TASA` (24.80165°N, 121.00111°E, 40 m), 10° minimum elevation.
3. `ImportTLEFile` for the 11 candidates (`R01_…` = most likely) and an 8U reference set; SGP4 propagation.
4. Access per candidate × station; pass tables with AOS/LOS, azimuths, max elevation, minimum range in `results/stk/`.
5. Scenario saved to `~/Documents/STK 10/FindTORO2/`.

Implementation notes: STK 10 Connect replies with a bare 3-byte `ACK` for commands without output, and a padded
42-byte header plus byte count for commands with output; `ImportTLEFile` names satellites `tle-<NORAD>` regardless
of the name line; the lab's "Access" report style is customized, so intervals are taken from the Access command
payload and look angles from a facility-side "AER" report.

## 6. Space-Track history: phase back-extrapolation (inconclusive)

```bash
python scripts/fetch_spacetrack_history.py        # 10,909 elsets, 113 objects, 2025-12-17 .. 2026-01-10
python scripts/analyze_deployment_order.py
```

**Key limitation: these objects only entered the public catalog on 2025-12-18, 20 days after deployment.**
Space-Track quirks: in `gp_history` the `INTLDES` field is empty and `OBJECT_ID` does not accept the `^` prefix
operator; query `NORAD_CAT_ID/66666--66790` with `EPOCH/>date/EPOCH/<date`.

Linearly extrapolating each object's along-track phase (relative to a reference object) back to the deployment epoch
gives Spearman ρ = 0.3 between phase and separation time, with a residual σ ≈ 16° while the whole 30-minute deployment
sequence spans only ~13° of phase. The signal is the same size as the noise, so **this dataset can neither confirm nor
refute the GCAT assignment**. A quadratic extrapolation over 20 days diverges (σ ≈ 94°) and was discarded. The three
objects that come out "earliest" (R, DD, H) are exactly the three highest-drag objects: a bias of the linear method,
not evidence.

## 7. Area-to-mass ratio from decay rate (`scripts/estimate_ballistic.py`)

### 7.1 Method

- Near-circular orbit: `da/dt = −ρ (Cd A/m) √(μa)`, Cd = 2.2.
- ρ from NRLMSISE-00, averaged over 48 points along the SGP4 orbit, daily F10.7/Ap from the Celestrak space-weather file
  (F10.7 114–189 in the 2025-12-19 .. 2026-01-08 window).
- da/dt from a Theil–Sen (median) slope over all element sets in the window, **after rejecting bad element sets**:
  OBJECT H has 17 cross-tagged sets between 2025-12-24 and 12-29 (altitude jumping 501–514 km, eccentricity ×4, B* flipping sign).
  Without the filter a least-squares fit gives a nonsensical positive slope.

### 7.2 Calibration on identified objects

| Class | Derived A/m (m²/kg) |
|--|--|
| Attitude-controlled 8U: BRO-17 / BRO-20 / Black Kite-1 / T.MicroSat-1 | 0.0057 / 0.0062 / 0.0085 / 0.0092 |
| 3U Dove (Flock 4H, deployed wings) | 0.0094–0.0098, close to the theoretical tumbling value ~0.011 |
| 6U with deployed panels (AE5R A/B/C) | 0.019–0.021 |
| PocketQubes (Sari, Hunity) | 0.031–0.037 |

### 7.3 Unidentified objects

| NORAD | Object | GCAT name | Rejected elsets | A/m (m²/kg) |
|--|--|--|--|--|
| 66681 | OBJECT R | CTC-1B (16U, 21 kg) | 0 | 0.0242 |
| **66673** | **OBJECT H** | **TORO2** | 17 | **0.0210** |
| 66765 | OBJECT DD | WISDOM B (3U) | 0 | 0.0185 |
| 66761 / 66691 | OBJECT CZ / AB | TRYAD 2 / 1 (6U) | 0 / 4 | 0.0147 / 0.0144 |
| 66759 | OBJECT CX | Phasma-Lamarr (3U) | 15 | 0.0101 |
| 66676 | OBJECT L | HCT-SAT2 (1U) | 17 | 0.0094 |
| 66690 / 66760 | OBJECT AA / CY | SPiN 2 / PW-6U | 3 / 10 | 0.0080 / 0.0078 |
| 66773 / 66750 | OBJECT DM / CN | CTC-1A / 1C | 0 / 10 | 0.0077 / 0.0072 |

### 7.4 Method validation on PARUS-6U1 (NORAD 68456, 2026-067AS)

A satellite whose state is known: the lab's 6U, launched 2026-03-30 on Transporter-16, 7 kg, panels stowed, ADCS only
detumbling, no attitude solution. Its beacons show IMU rates of 5–10 deg/s in May–June 2026 and 2–7 deg/s in September,
TUMB/DES/EKF flags always 0: a genuine random tumble, so the "surface area / 4" model applies.

| Item | Value |
|--|--|
| Theory (6U 0.1×0.2×0.3 m, surface 0.22 m² / 4 / 7 kg) | **0.0079 m²/kg** |
| Observed (66 elsets, none rejected, 516 km, ρ 4.97e-13 kg/m³, da/dt −0.037 km/day) | **0.0075 m²/kg** |
| Observed / theory | **0.95** |
| Same-launch references: TORO-3 (Pyras 8U, 12 kg, controlled) / BRO-19 / Black Kite-2 / AISSAT-4 | 0.0086 / 0.0052 / 0.0101 / 0.0090 |

The absolute error of the method on a known tumbling object is 5%, so the 0.021 m²/kg derived for OBJECT H is a
trustworthy absolute value.

### 7.5 Projected area from the CAD model (`scripts/projected_area.py`)

The deployed-configuration assembly (`8u_asm_0312.stp`, Creo export, 88 solids, envelope 327 × 498 × 454 mm) was
converted to STL with FreeCAD 1.1 headless (1 mm tessellation, 4.7e5 triangles). 4 million surface sample points were
projected along 300 directions uniformly distributed on the sphere and counted on a 2 mm pixel grid. This silhouette
method correctly accounts for panels shadowing the body and each other, which "surface area / 4" does not.

| Quantity (11 kg) | Area (m²) | A/m (m²/kg) |
|--|--|--|
| **Random-tumble mean projected area** | **0.1405** | **0.0128** |
| Maximum projection (largest face into the flow) | 0.1999 | 0.0182 |
| Minimum projection | 0.0403 | 0.0037 |
| Along +X / +Y / +Z | 0.1965 / 0.1044 / 0.0295 | 0.0179 / 0.0095 / 0.0027 |
| Convex hull / 4 (equals the earlier hand estimate) | 0.1700 | 0.0155 |

Interpretation:
- The hand estimate 0.0155 was the convex hull / 4 and overstates the tumbling mean by ~20%; the correct mean is 0.0128.
- OBJECT H's 0.021 is 1.64× the tumbling mean but only 15% above the largest-face-into-flow value 0.0182. In free
  molecular flow a flat plate normal to the flow has Cd ≈ 2.6–3.0 rather than 2.2, which closes that gap.
- So if H is TORO-2, **it is not tumbling randomly; the panel face is biased toward ram.** After nine months without
  control, eddy-current damping and gravity gradient commonly slow a spacecraft into a passive principal-axis attitude.
  PARUS-6U1 still tumbles at 2–10 deg/s and fits the random model; TORO-2 may have slowed down. This is testable from the
  fading period of any received signal.
- Stowed panels (≤ 0.0064) or controlled attitude (0.0037) remain excluded; DM / CN at 0.007–0.008 correspond to those cases.

## 9. Correction (2026-09-16): OBJECT H is not TORO-2

Libre Space / SatNOGS (fredy) replied that **OBJECT H (66673) = PHASMA-LAMARR and OBJECT R (66681) = PHASMA-DIRAC**, both 3U
CubeSats with deployed panels, identified from SatNOGS Network and third-party RF observations plus ikhnos Doppler analysis
(community.libre.space PHASMA thread, post 133, 2026-01-28). RF evidence takes precedence over any orbital-dynamics inference.

### 9.1 What went wrong

- **GCAT's name assignments for this launch are unreliable**: H (TORO2), R (CTC-1B), CX (Lamarr) and CJ (Dirac) were all wrong,
  and GCAT omits 3UCubed-A. Components A and B of the score (§4) rested on that; their weights are now zero.
- **A/m alone cannot settle identity**: H's 0.021 m²/kg fits "8U, 11 kg, panels deployed, face into flow" just as well as
  "3U, 5 kg, panels deployed, tumbling". In hindsight, H and R having near-identical A/m (0.021 / 0.024) should have flagged
  them as a same-design pair, which the PHASMA twins are.
- Lesson: before proposing a candidate, **check SatNOGS DB (entries for each unknown NORAD, and `norad_follow_id` on the 98xxx
  temporary entries) and the community.libre.space launch thread**, and exclude RF-confirmed objects. These now live in
  `data/identifications.json` and the ranking script excludes them automatically.

### 9.2 SatNOGS DB status (2026-09-17)

- Unknown NORADs with a SatNOGS entry mapped to a catalog object: only 66673 and 66681 (PHASMA). The other nine unknowns have no entry.
- Temporary entries still `follow=None`: TORO-2 (98495), SPIN-2 (98471), TRYAD-1/2 (98514/98472), CTC-1A/B/C (98482/81/80),
  PW-6U (98513), 3UCUBED-A (98517). WISDOM B has no entry.
- HCT-SAT2 (98470) follows 66671, which 18 SDS names ANISCSAT-1; one of the two is wrong, so OBJECT L need not be HCT-SAT2.
- 3UCubed-A is transmitting (437.01 MHz beacon every 60 s, too weak to decode) and has **body-mounted** cells only.

### 9.3 Re-pairing using only name-independent A/m

Ten unknown objects (L, AA, AB, CN, CX, CY, CZ, DD, DM, plus CJ with no TLE since April) against ten unmapped payload names
(TORO-2, SPiN-2, TRYAD-1, TRYAD-2, CTC-1A/B/C, PW-6U, 3UCubed-A, WISDOM B). Grouping by the §7 A/m values:

| Group | Objects (A/m, m²/kg) | Plausible payloads | Note |
|--|--|--|--|
| Low 0.0072–0.0080 | CN, DM, CY, AA | CTC-1 ×3 (16U, 21 kg), PW-6U (6U), 3UCubed-A (3U, body-mounted cells) | DM/CN pair like CTC-1 twins |
| Mid 0.0094–0.0101 | L, CX | WISDOM B (its twin WISDOM A measures 0.0090), SPiN-2 (3U) | |
| High 0.0136–0.0185 | **AB, CZ** (0.0144/0.0147, a pair), **DD** (0.0185), **CJ** (0.0136) | TRYAD-1/2 (pair → AB/CZ), **TORO-2**, plus one unknown | 4 objects for 3 names; the extra one can only be SPiN-2 or PW-6U with large deployables |

TORO-2 CAD theory: random tumble 0.0128, face-on 0.0182 (§7.5).
- **OBJECT DD (66765)**: 0.0185 = 1.02× the face-on value; has a current TLE; at 489 km it is one of the three fastest-decaying
  objects of the launch (the other two are the PHASMA pair).
- **OBJECT CJ (66746)**: 0.0136 = 1.06× the tumbling value; but 18 SDS lost track of it after 2026-04-07 (last element sets normal, no decay record), so there is no usable TLE.

Each matches one attitude hypothesis perfectly, so A/m cannot separate them. The PARUS-6U1 experience (still tumbling at
2–10 deg/s after five months) gives random tumbling a slightly higher prior, but DD has a usable TLE and CJ does not, so
**DD is tracked first**.

### 9.4 Open items

1. ~~Space-Track: last element sets and satcat status of 66746~~ **Done (2026-09-17)**: CJ's element sets are normal up to 2026-04-07 04:45 UTC (mean motion 15.2217, B* ≈ 9e-4, steady decay), then nothing; satcat has no DECAY date. So it was not re-entry but a lost track by 18 SDS, possibly merged into a neighbouring object's track. Next: fetch all objects' element sets for 5–9 April and compute CJ's plane/phase distance to each, to see whether it coincides with one (e.g. DD).
2. ~~Space-Track satcat `RCS_SIZE`~~ **Done: no discriminating power.** Everything from 0.25 kg PocketQubes to 16U is MEDIUM; only large satellites are LARGE.
3. Ask SatNOGS to schedule observations on OBJECT DD, and whether SPiN-2 (98471) signals have ever been Doppler-fitted to DD
   or CJ; if SPiN-2 is one of them, TORO-2 is the other.

### 9.5 CJ was not merged; the long-window A/m shows both DD and CJ changing attitude (2026-09-17)

With element sets for all objects from 2025-12-16 to 2026-04-08 (44,230 sets):

- **No neighbour to merge into**: propagating every object to CJ's last epoch (2026-04-07 04:45 UTC), the nearest is IRIDE FM6 at
  119 km and 1.0° along-track, with a mean-motion difference of 0.019 rev/day (different altitude); DD is not in the top 15.
  No unknown object shows a mean-motion jump between 1 and 20 April. CJ is a distinct object that 18 SDS simply lost, not a duplicate of DD.
- **Long window (2026-01-10 .. 04-05) vs short window (2025-12-19 .. 01-08)**:

| Object | 12-19 .. 01-08 | 01-10 .. 04-05 | Change |
|--|--|--|--|
| PHASMA-LAMARR (H) / DIRAC (R) | 0.0210 / 0.0242 | 0.0205 / 0.0229 | −2% / −5% (stable) |
| AB / CZ (TRYAD pair) | 0.0144 / 0.0147 | 0.0133 / 0.0135 | −8% / −8% |
| CX, L, AA, CY, DM, CN, WISDOM A, BRO-17, T.MicroSat-1 | — | — | all within ±7% |
| **DD** | 0.0185 | **0.0153** | **−17%** |
| **CJ** | 0.0136 | **0.0193** | **+42%** |

Passive objects keep their A/m between the two windows (even the PHASMA twins within 5%); only DD and CJ change, in opposite
directions: DD drops from near "face into flow" (0.0182) toward "random tumble" (0.0128), CJ rises from "random tumble" to slightly
above face-on (0.0193 ≈ 1.06× the face-on value; a Cd a little above 2.2 explains it). That is the signature of a spacecraft
**without attitude control whose rotational state is still evolving**, which is TORO-2's situation, and both values sit in or near
TORO-2's CAD range [0.0128, 0.0182]. A/m still cannot decide between DD and CJ; DD has a TLE, so DD is tracked first.

## 10. Re-search on 2026-12-05 (12 months of data)

### 10.1 Catalog and SatNOGS status
- Space-Track (own login): 126 entries for 2025-276; still unnamed with element sets: L, AA, AB, CN, CX, CY, CZ, DD, DM
  (OBJECT DP = PHI-1); the last element set of CJ is 2026-04-07. Two late-catalogued payloads, FGN-TUG-S01 (100399) and
  FRG-10D1 (100400), are not TORO-2. No analyst objects (8xxxx) in the plane.
- SatNOGS DB: TORO-2 (98495) has followed 66765 (DD) since 2026-09-17. None of the other eight unnamed objects has an entry or
  a follower; SPiN-2, TRYAD-1/2, CTC-1A/B/C, PW-6U and 3UCubed-A still use year-old pre-launch supplemental TLEs.
- TORO-2 observations on DD: forum post #253 (PE0SAT, 24 h STRF) found no unknown signal at 401.580 MHz. Four Network
  observations on 2026-11-20 are vetted "good", but the signal is **NasbSat-1 (67289, 401.600 MHz GMSK 2k4, one burst every
  35 s)**: `scripts/doppler_match.py` fits the burst points from three stations with RMS 0.32 kHz and a fitted frequency of
  401.6001 MHz; every other candidate is above 3.9 kHz RMS. So there is still no TORO-2 signal anywhere.

### 10.2 Twelve-month A/m series (`scripts/am_timeseries.py`, `results/am_timeseries.md`)
Raw A/m drifts for all objects together (time-varying atmosphere-model bias: about 1.4-1.5x high in Dec-Mar, about 0.6x low in
November). The 2026-04-16..05-15 window, where the method was validated on PARUS-6U1 to 5%, is the absolute anchor, and a
common-mode factor from passive objects is divided out. **The absolute values in sections 7 and 9, computed in the Dec-Jan
window, were about 1.5x too high** (the PHASMA pair is 0.016-0.017, not 0.021-0.024).

| Object | Corrected A/m median (m2/kg) | 12-month spread | Reading |
|--|--|--|--|
| **DD (66765)** | **0.0134** (0.0103-0.0153) | **37%** | The only unnamed object with element sets whose A/m changes; median = 1.05x the TORO-2 deployed-tumbling theory 0.0128 |
| CJ (66746) | 0.0119 -> 0.0165 (until April) | 31% | Also changing, also inside the TORO-2 deployed range; track lost, no TLE |
| AB / CZ | 0.0102 / 0.0100 | 9% / 7% | Steady twins (TRYAD pair) |
| **CX (66759)** | **0.0074** | 6% | Singleton; = 0.95x the TORO-2 stowed-tumbling theory 0.0078 |
| L (66676) | 0.0065 | 4% | Twin of WISDOM-A (0.0064): WISDOM-B |
| AA / CY / DM / CN | 0.0058 / 0.0057 / 0.0055 / 0.0051 | 2-5% | Four near-identical: CTC-1 x3 plus one |
| Ref: PHASMA-LAMARR / DIRAC | 0.0160 / 0.0168 | 23% / 5% | 3U with deployed panels |
| Ref: BRO-17 / BRO-20 / T.MicroSat-1 | 0.0043 / 0.0043 / 0.0065 | | 8U |

TORO-2 (11 kg) theory: deployed tumbling 0.0128, deployed face-on 0.0182, stowed tumbling 0.0078 (body 226x100x454 mm, surface / 4).

### 10.3 Conclusion and tracking order (`data/candidate_order.json`)
1. **DD (66765)**: still the best physical match (after the absolute correction it sits on the deployed-tumbling value).
2. **CX (66759)**: if the panels never deployed (the spacecraft never booted), this is the only singleton that fits. New first backup.
3. AA, CY, DM, CN: one of the four is not a CTC-1; cannot be split further.
4. AB, CZ, L: clear twin signatures, least likely.
If CJ is TORO-2 there is currently no way to track it. Of these nine TLEs only DD is used in SatNOGS, by TORO-2 itself.
Ground-station handoff: [handoff_ground_station.md](handoff_ground_station.md).

## 11. OBJECT CJ ruled out: it belongs to the FGN-TUG-S01 orbital-tug mission (2026-12-06)

Script `scripts/cj_maneuver_check.py`, result `results/cj_maneuver_check.md`.

**Why CJ dropped out of the catalog.** Element sets for 66746 kept arriving at the normal cadence right up to 2026-04-07
(about 35 per 14 days, largest gap 1 day). It did not fade out; it stopped abruptly. The satcat has no decay date and no other
object was within 119 km at its last epoch. Its element history shows it was never a passive object:

- **An orbit-plane change between 2025-12-21 and 12-24.** Inclination went from 97.442 deg to 97.383 deg, semi-major axis dropped
  6 km, eccentricity went from 0.0001 to 0.0013. For the next four months its inclination stayed 0.056 deg below every other object
  of the launch (which agree with each other to +/-0.005 deg), and its RAAN drifted away at -0.0054 deg/day, as J2 predicts for that
  offset; the drift extrapolates back to zero around 2025-12-27. A 0.056 deg plane change needs about 7.5 m/s. Drag cannot do that.
- **Later persistent orbit raises**: +0.8 km around 2026-01-20 and +0.9 km on 2026-02-12. DD, CX and PHASMA-LAMARR show none.
- **Between the raises its decay rate is steady**, close to PHASMA-LAMARR. The "CJ A/m rose from 0.0119 to 0.0165" reported in
  sections 9.5 and 10.2 was an artefact of the raises falling inside the 30-day windows.
  **"Only DD and CJ have a varying A/m" is corrected to "only DD".**

**What it is.** The catalog later gained 2025-276EE = **FGN-TUG-S01** (NORAD 100399, Turkey, about 1215 x 530 km, inclination
97.369 deg) and 2025-276EF = FRG-10D1 (NORAD 100400, about 704 x 526 km, 97.380 deg). They are the only objects of the launch in
the same offset plane as CJ (everything else is at 97.40-97.41 deg; the two PELICANs at 97.27 deg are unrelated). The first post of
the SatNOGS thread lists FGN-TUG-S01 as deployed directly from Falcon 9. Back-propagating the present nodal rate of the tug puts its
departure from the common plane in late December 2025 (assuming its orbit has changed little since; good to a few weeks), which
matches the date of the plane change seen on CJ.

Inference: before 12-22, 66746 was the tug before its burn (very low drag at the time); after 12-24 the number followed an object of
the tug mission left near 500 km in the new plane (a stage of the tug, FRG-10D1, or another separated part; these cannot be told
apart). The most likely reason for the loss on 2026-04-07 is another manoeuvre, after which observations no longer matched the old
elements, and the objects were re-catalogued later as 100399 / 100400. Space-Track does not publish reasons, so this last step is
an inference.

**Consequences for TORO-2.**
- CJ is not TORO-2: a satellite released directly by Falcon 9 and silent ever since cannot make a 7.5 m/s plane change in its third
  week and raise its orbit afterwards.
- The only unnamed singletons that still have element sets are **DD** and **CX**. DD is the only one whose A/m varies with time.
- Nine unidentified objects remain for ten unmatched names (TORO-2, SPiN-2, TRYAD-1/2, CTC-1A/B/C, PW-6U, 3UCubed-A, WISDOM B),
  so one payload has no object of its own in the catalog. That payload could be TORO-2; this cannot be excluded.

**SatNOGS check (2026-12-06).** Nobody in the thread (13951, up to post 255) or anywhere on the forum has identified OBJECT DD;
the only mentions are element-set dumps from December 2025 and our own post 251. TORO-2 (98495) follows 66765 in the DB because we
asked for it on 2026-09-17, so that link is **not independent evidence**. No TORO-2 network observation since 2026-11-21 shows a signal.

## 8. Ground-station operations (from 2026-09-16: track OBJECT DD first; CJ depends on its Space-Track status)

- Track `results/toro2_candidate_tles.txt` entry 1 (OBJECT H) first; passes in `results/stk/access_R01_*`.
- H has high drag (n-dot ~1.5e-4 rev/day²); refresh TLEs daily (`fetch_data.py` → `analyze_candidates.py` → `stk_build_scenario.py`).
- If several passes yield nothing, move to OBJECT R (66681), then AB / CZ, then DM / CN.
- Sweep Doppler around the expected downlink during the highest-elevation minutes of each pass.
