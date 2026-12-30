# BearingLifeKit

A zero-dependency Python 3 rolling-bearing life toolkit. It implements the
ISO 281 style basic rating-life model: L10 life, equivalent dynamic load,
hours ↔ million-revolutions conversion, reliability modification, and the
dynamic capacity required for a target life.

> An engineering estimation aid — not a substitute for a bearing
> manufacturer's catalogue selection calculation.

## 1. Features

- L10 basic rating life `L10 = (C/P)^p` in million revolutions; `p = 3` for
  ball bearings, `p = 10/3` for roller bearings.
- Equivalent dynamic load `P = X·Fr + Y·Fa`.
- Life conversion between million revolutions and operating hours at a
  given speed (rpm).
- Reliability factor a1 (90–99%, ISO 281 table with linear interpolation)
  and modified life `Lnm = a1·aISO·L10`.
- Inverse calculation: dynamic capacity C required for a target life in
  hours or million revolutions.
- Static safety factor `s0 = C0/P0`.
- Full CLI with `--json` output; standard library only.

## 2. Installation

No installation needed (Python ≥ 3.10):

```bash
git clone <repository-url>
cd bearinglifekit
python3 bearinglifekit.py --help
```

Or copy `bearinglifekit.py` into your project and `import` it.

## 3. Usage

```python
from bearinglifekit import calculate, equivalent_dynamic_load

p = equivalent_dynamic_load(radial_load=4.0, axial_load=2.0, x_factor=0.56, y_factor=1.6)
result = calculate(20.0, p, bearing_type="ball", speed_rpm=1000, reliability_percent=95)
print(result.l10_mrev, result.l10_hours, result.modified_life_hours)
```

Any load unit works (e.g. kN) as long as C and P share it.

## 4. API

| Function | Description |
|---|---|
| `life_exponent(bearing_type)` | 3 for ball, 10/3 for roller (aliases like deep_groove, tapered) |
| `equivalent_dynamic_load(fr, fa, x, y)` | Equivalent load P = X·Fr + Y·Fa |
| `basic_rating_life_mrev(c, p, type)` | L10 life in million revolutions |
| `modified_rating_life_mrev(c, p, type, reliability, a_iso)` | Modified life Lnm (Mrev) |
| `hours_from_mrev(mrev, rpm)` / `life_hours(...)` | Million revolutions → hours |
| `mrev_from_hours(hours, rpm)` | Hours → million revolutions |
| `reliability_factor(percent)` | Reliability factor a1 (90–99) |
| `required_dynamic_capacity(p, hours, rpm, ...)` | C required for a target life in hours |
| `required_capacity_for_mrev(p, mrev, ...)` | C required for a target life in Mrev |
| `static_safety_factor(c0, p0)` | Static safety factor s0 |
| `calculate(c, p=None, *, radial_load=None, ...)` | All-in-one; returns a `BearingLife` dataclass (`.to_dict()`) |

Invalid inputs (non-positive loads, zero speed, reliability outside
90–99, …) raise `ValueError`.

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

Subcommands: `life`, `hours`, `mrev`, `equivalent`, `reliability`,
`required`, `safety`. All support `--json`; errors exit with code 2.

## 6. Formulas and notes

- L10 is the life 90% of a population of identical bearings is expected to
  reach or exceed.
- Reliability factor a1: 90%→1.00, 95%→0.62, 96%→0.53, 97%→0.44,
  98%→0.33, 99%→0.21, linearly interpolated in between.
- `a_iso` is the life-modification factor (lubrication, contamination,
  material, …), default 1, supplied by the user for their conditions.
- X/Y factors and the e value depend on bearing type and Fa/Fr, Fa/C0;
  look them up in the manufacturer's catalogue.

## 7. Tests

```bash
python3 -m unittest discover -s tests -v
```

35 unittests covering exponents, equivalent load, L10, conversions,
reliability, inverse sizing, static safety, and the CLI.

## 8. License

MIT — see [LICENSE](LICENSE).
