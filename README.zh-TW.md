# BearingLifeKit

零依賴 Python 3 滾動軸承壽命工具：依 ISO 281 風格的基本額定壽命模型，計算 L10 壽命、當量動載荷、壽命小時與百萬轉互換、可靠性修正係數，以及目標壽命所需的額定動載荷。

> 本工具為工程估算輔助，不能取代軸承廠商型錄的正式選型計算。

## 1. 功能

- L10 基本額定壽命：`L10 = (C/P)^p`（百萬轉），球軸承 `p=3`，滾子軸承 `p=10/3`。
- 當量動載荷：`P = X·Fr + Y·Fa`。
- 壽命換算：百萬轉 ↔ 工作小時（給定轉速 rpm）。
- 可靠性修正係數 a1（90%–99%，ISO 281 表值 + 線性插值）與修正壽命 `Lnm = a1·aISO·L10`。
- 反算：目標壽命（小時或百萬轉）所需的額定動載荷 C。
- 靜載安全係數 `s0 = C0/P0`。
- 完整 CLI，支援 `--json` 輸出；純標準函式庫，零第三方依賴。

## 2. 安裝

無需安裝，下載後直接使用（Python ≥ 3.10）：

```bash
git clone <儲存庫位址>
cd bearinglifekit
python3 bearinglifekit.py --help
```

也可把 `bearinglifekit.py` 複製到你的專案中直接 `import`。

## 3. 用法

```python
from bearinglifekit import calculate, equivalent_dynamic_load

p = equivalent_dynamic_load(radial_load=4.0, axial_load=2.0, x_factor=0.56, y_factor=1.6)
result = calculate(20.0, p, bearing_type="ball", speed_rpm=1000, reliability_percent=95)
print(result.l10_mrev, result.l10_hours, result.modified_life_hours)
```

載荷單位任意但須一致（如 kN）：C 與 P 同單位即可。

## 4. API

| 函式 | 說明 |
|---|---|
| `life_exponent(bearing_type)` | 球軸承 3，滾子軸承 10/3（支援 deep_groove、tapered 等別名） |
| `equivalent_dynamic_load(fr, fa, x, y)` | 當量動載荷 P = X·Fr + Y·Fa |
| `basic_rating_life_mrev(c, p, type)` | L10 壽命（百萬轉） |
| `modified_rating_life_mrev(c, p, type, reliability, a_iso)` | 修正壽命 Lnm（百萬轉） |
| `hours_from_mrev(mrev, rpm)` / `life_hours(...)` | 百萬轉 → 小時 |
| `mrev_from_hours(hours, rpm)` | 小時 → 百萬轉 |
| `reliability_factor(percent)` | 可靠性係數 a1（90–99） |
| `required_dynamic_capacity(p, hours, rpm, ...)` | 目標小時壽命所需 C |
| `required_capacity_for_mrev(p, mrev, ...)` | 目標百萬轉壽命所需 C |
| `static_safety_factor(c0, p0)` | 靜載安全係數 s0 |
| `calculate(c, p=None, *, radial_load=None, ...)` | 一次算全，回傳 `BearingLife` 資料類別（`.to_dict()`） |

非法輸入（非正載荷、轉速為零、可靠度超出 90–99 等）拋出 `ValueError`。

## 5. CLI

```bash
python3 bearinglifekit.py life --capacity 20 --load 2 --rpm 1000 --json
python3 bearinglifekit.py life --capacity 20 --radial 4 --axial 2 --x 0.56 --y 1.6 --type roller
python3 bearinglifekit.py equivalent --radial 4 --axial 2 --x 0.56 --y 1.6
python3 bearinglifekit.py hours --mrev 1000 --rpm 1000
python3 bearinglifekit.py mrev --hours 16667 --rpm 1000
python3 bearinglifekit.py reliability --percent 95
python3 bearinglifekit.py required --load 2 --hours 20000 --rpm 1500 --type roller --reliability 95
python3 bearinglifekit.py safety --static-capacity 15 --static-load 5
```

子命令：`life`、`hours`、`mrev`、`equivalent`、`reliability`、`required`、`safety`；均支援 `--json`，出錯時結束碼為 2。

## 6. 公式與說明

- L10 表示 90% 的同批軸承預期達到或超過的壽命。
- 可靠性係數 a1：90%→1.00、95%→0.62、96%→0.53、97%→0.44、98%→0.33、99%→0.21，中間值線性插值。
- `a_iso` 為壽命修正係數（潤滑、污染、材料等綜合影響），預設 1，由使用者依工況給定。
- X/Y 係數與 e 值取決於軸承型號與 Fa/Fr、Fa/C0，請查廠商型錄後傳入。

## 7. 測試

```bash
python3 -m unittest discover -s tests -v
```

共 35 個 unittest，涵蓋指數、當量載荷、L10、換算、可靠性、反算、靜載安全係數與 CLI。

## 8. 授權條款

MIT，見 [LICENSE](LICENSE)。
