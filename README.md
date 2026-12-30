# BearingLifeKit

零依赖 Python 3 滚动轴承寿命工具：按 ISO 281 风格的基本额定寿命模型，计算 L10 寿命、当量动载荷、寿命小时与百万转互换、可靠性修正系数，以及目标寿命所需的额定动载荷。

> 本工具为工程估算辅助，不能替代轴承厂商样本的正式选型计算。

## 1. 功能

- L10 基本额定寿命：`L10 = (C/P)^p`（百万转），球轴承 `p=3`，滚子轴承 `p=10/3`。
- 当量动载荷：`P = X·Fr + Y·Fa`。
- 寿命换算：百万转 ↔ 工作小时（给定转速 rpm）。
- 可靠性修正系数 a1（90%–99%，ISO 281 表值 + 线性插值）与修正寿命 `Lnm = a1·aISO·L10`。
- 反算：目标寿命（小时或百万转）所需的额定动载荷 C。
- 静载安全系数 `s0 = C0/P0`。
- 完整 CLI，支持 `--json` 输出；纯标准库，零第三方依赖。

## 2. 安装

无需安装，克隆/下载后直接使用（Python ≥ 3.10）：

```bash
git clone <仓库地址>
cd bearinglifekit
python3 bearinglifekit.py --help
```

也可把 `bearinglifekit.py` 复制到你的项目中直接 `import`。

## 3. 用法

```python
from bearinglifekit import calculate, equivalent_dynamic_load

p = equivalent_dynamic_load(radial_load=4.0, axial_load=2.0, x_factor=0.56, y_factor=1.6)
result = calculate(20.0, p, bearing_type="ball", speed_rpm=1000, reliability_percent=95)
print(result.l10_mrev, result.l10_hours, result.modified_life_hours)
```

载荷单位任意但须一致（如 kN）：C 与 P 同单位即可。

## 4. API

| 函数 | 说明 |
|---|---|
| `life_exponent(bearing_type)` | 球轴承 3，滚子轴承 10/3（支持 deep_groove、tapered 等别名） |
| `equivalent_dynamic_load(fr, fa, x, y)` | 当量动载荷 P = X·Fr + Y·Fa |
| `basic_rating_life_mrev(c, p, type)` | L10 寿命（百万转） |
| `modified_rating_life_mrev(c, p, type, reliability, a_iso)` | 修正寿命 Lnm（百万转） |
| `hours_from_mrev(mrev, rpm)` / `life_hours(...)` | 百万转 → 小时 |
| `mrev_from_hours(hours, rpm)` | 小时 → 百万转 |
| `reliability_factor(percent)` | 可靠性系数 a1（90–99） |
| `required_dynamic_capacity(p, hours, rpm, ...)` | 目标小时寿命所需 C |
| `required_capacity_for_mrev(p, mrev, ...)` | 目标百万转寿命所需 C |
| `static_safety_factor(c0, p0)` | 静载安全系数 s0 |
| `calculate(c, p=None, *, radial_load=None, ...)` | 一次算全，返回 `BearingLife` 数据类（`.to_dict()`） |

非法输入（非正载荷、转速为零、可靠度超出 90–99 等）抛出 `ValueError`。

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

子命令：`life`、`hours`、`mrev`、`equivalent`、`reliability`、`required`、`safety`；均支持 `--json`，出错时退出码为 2。

## 6. 公式与说明

- L10 表示 90% 的同批轴承预期达到或超过的寿命。
- 可靠性系数 a1：90%→1.00、95%→0.62、96%→0.53、97%→0.44、98%→0.33、99%→0.21，中间值线性插值。
- `a_iso` 为寿命修正系数（润滑、污染、材料等综合影响），默认 1，由使用者按工况给定。
- X/Y 系数与 e 值取决于轴承型号与 Fa/Fr、Fa/C0，请查厂商样本后传入。

## 7. 测试

```bash
python3 -m unittest discover -s tests -v
```

共 35 个 unittest，覆盖指数、当量载荷、L10、换算、可靠性、反算、静载安全系数与 CLI。

## 8. 许可证

MIT，见 [LICENSE](LICENSE)。
