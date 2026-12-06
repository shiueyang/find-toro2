# find-toro2 — 用 STK 10 尋找 TORO-2 的正確 TLE

TORO-2（Pyras / TASA，8U CubeSat，約 15 kg）於 2025-11-28 18:44 UTC 搭乘 SpaceX **Transporter-15**
（COSPAR 2025-276，Vandenberg SLC-4E，SSO ~510 km）升空，入軌後未收到 beacon。
本專案假設衛星仍在軌、只是 beacon 未開，目標是從 Celestrak / Space-Track 上
Transporter-15 的 **未識別物件（TRANSPORTER-15 OBJECT xx）** 中找出最可能是 TORO-2 的 TLE，
並在實驗室的 STK 10 中建立場景、計算對 NTUT / TASA 地面站的過境時段，供地面站盲追。

## 目前結論（2026-12-05 重新搜尋）

- **主候選仍是 OBJECT DD（66765）**：12 個月、共模修正後的 A/m 中位 0.0134 m²/kg，等於 TORO-2「帆板展開、翻滾」理論值 0.0128 的 1.05 倍，
  而且是唯一 A/m 會隨時間變動（0.0103~0.0153）的未命名物件。SatNOGS 自 2026-09-17 起已讓 TORO-2 追 DD，至今沒有收到 TORO-2 訊號
  （11 月 20 日 4 筆標為 good 的觀測經都卜勒擬合是 NasbSat-1，401.600 MHz）。
- **新的第一備援 OBJECT CX（66759）**：穩定的 0.0074，等於 TORO-2「帆板收合」理論 0.0078 的 0.95 倍，且沒有雙胞胎。但帆板是分離後自動展開、不需要 OBC（2026-12-06 確認），CX 只在展開機構故障時成立。
- 其次 AA、CY、DM、CN（四顆幾乎相同，CTC-1 ×3 加一顆），最後 AB、CZ（TRYAD 對）、L（WISDOM-B）。CJ 已排除：它屬於土耳其軌道拖船 FGN-TUG-S01 的任務（2025-12 做過軌道面改變，見 docs/method.md §11）。
- 先前用 12 月~1 月視窗算的絕對 A/m 高估約 1.5 倍，已改用 PARUS-6U1 驗證過的 4~5 月視窗為基準。詳見 [docs/method.zh-TW.md §10](docs/method.zh-TW.md)。
- 這 9 組 TLE 在 SatNOGS 上除 DD（TORO-2 自己）外沒有任何人使用。OBJECT H / R 是 PHASMA 雙星（§9）。
- **地面站交接文件：[docs/handoff_ground_station.md](docs/handoff_ground_station.md)**（目標：打開 beacon）。

候選 TLE：[results/toro2_candidate_tles.txt](results/toro2_candidate_tles.txt)；A/m 時間序列：[results/am_timeseries.md](results/am_timeseries.md)；
過境表：[results/stk/pass_schedule.csv](results/stk/pass_schedule.csv)（R01 = DD、R02 = CX …）。

## 每日更新流程

```bash
python scripts/fetch_data.py            # 重抓 Celestrak TLE / SATCAT / GCAT
python scripts/analyze_candidates.py    # 重新排名，輸出候選 TLE 與 STK 用 .tce
python scripts/stk_build_scenario.py    # 在已開啟的 STK 10 建立/更新 FindTORO2 場景，輸出 7 天過境表
```

（可選，需 Space-Track 帳號）`fetch_spacetrack_history.py` → `estimate_ballistic.py` 會重算各物件的 A/m，
`analyze_candidates.py` 偵測到 `results/ballistic_estimate.csv` 時會把它納入評分（權重 0.35）。

需求：Python 3.10+、`pip install -r requirements.txt`、STK 10 已開啟（Connect 走 TCP 5001）。

## 獨立驗證（需自己的 Space-Track 帳號）

```bash
set SPACETRACK_USER=<login>
set SPACETRACK_PASS=<password>
python scripts/fetch_spacetrack_history.py
python scripts/analyze_deployment_order.py
```
檢查部署後前兩週各物件的沿軌相位順序是否與分離時刻對應，確認 OBJECT H 落在「第一顆分離」的位置。方法細節見 [docs/method.zh-TW.md](docs/method.zh-TW.md)。

## 目錄
```
data/raw/        Celestrak TLE / SATCAT、GCAT 目錄、TLE API 原始下載
data/processed/  給 STK ImportTLEFile 用的 .tce（候選 R01~R11、8U 對照組）
scripts/         下載、分析、STK 自動化、Space-Track 驗證腳本
results/         排名結果、候選 TLE、STK 過境報表（results/stk/）
docs/            方法說明
```

## 狀態
- [x] 步驟 1：資料收集（Celestrak 2025-276 全部物件 TLE + SATCAT，GCAT 識別表）
- [x] 步驟 2：候選物件分析與排名（OBJECT H / 66673 居首）
- [x] 步驟 3：STK 10 場景 FindTORO2 建立、NTUT / TASA 過境計算
- [x] 步驟 4：候選 TLE 交付（results/toro2_candidate_tles.txt）
- [x] 步驟 5：Space-Track 歷史 TLE 驗證（相位回推無鑑別力；衰減率支持 H 為失控 8U，備援改為 R）
- [x] 步驟 6：SatNOGS 回覆：H = PHASMA-LAMARR、R = PHASMA-DIRAC，候選改為 DD（備援 CJ）
- [x] 步驟 7：CJ 排除（FGN-TUG-S01 任務的物件，2026-12-06）
- [ ] 步驟 8：地面站對 DD、CX 的握手探測結果回饋
