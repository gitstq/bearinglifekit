"""BearingLifeKit - rolling bearing rating-life calculations.

Zero-dependency Python 3 implementation of the classic ISO 281 style
basic rating life model:

    L10 = (C / P) ** p          [million revolutions]
    L10h = L10 * 10**6 / (60 * n)   [hours at n rpm]

where ``C`` is the basic dynamic load rating, ``P`` the equivalent
dynamic bearing load, ``p = 3`` for ball bearings and ``p = 10/3``
for roller bearings.  L10 is the life that 90% of a population of
apparently identical bearings is expected to reach or exceed.

A reliability factor ``a1`` (ISO 281 table, interpolated) and an
optional life-modification factor ``a_iso`` give the modified life
``Lnm = a1 * a_iso * L10``.

This is an engineering estimation aid, not a substitute for a bearing
manufacturer's catalogue calculation.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass

__version__ = "1.0.0"
__all__ = [
    "BearingLife",
    "life_exponent",
    "equivalent_dynamic_load",
    "basic_rating_life_mrev",
    "modified_rating_life_mrev",
    "life_hours",
    "hours_from_mrev",
    "mrev_from_hours",
    "reliability_factor",
    "required_dynamic_capacity",
    "required_capacity_for_mrev",
    "static_safety_factor",
    "calculate",
    "main",
]

_BALL_ALIASES = {"ball", "balls", "ball_bearing", "deep_groove", "angular_contact"}
_ROLLER_ALIASES = {
    "roller", "rollers", "roller_bearing", "cylindrical", "tapered",
    "spherical", "needle", "thrust_roller",
}

# ISO 281 reliability factor a1: reliability % -> factor.
_RELIABILITY_TABLE = (
    (90.0, 1.00),
    (95.0, 0.62),
    (96.0, 0.53),
    (97.0, 0.44),
    (98.0, 0.33),
    (99.0, 0.21),
)


def _positive(name: str, value: float) -> float:
    v = float(value)
    if not math.isfinite(v) or v <= 0:
        raise ValueError(f"{name} must be a positive finite number, got {value!r}")
    return v


def _non_negative(name: str, value: float) -> float:
    v = float(value)
    if not math.isfinite(v) or v < 0:
        raise ValueError(f"{name} must be a non-negative finite number, got {value!r}")
    return v


def life_exponent(bearing_type: str = "ball") -> float:
    """Return the life exponent p: 3 for ball, 10/3 for roller bearings."""
    key = str(bearing_type).strip().lower().replace("-", "_").replace(" ", "_")
    if key in _BALL_ALIASES:
        return 3.0
    if key in _ROLLER_ALIASES:
        return 10.0 / 3.0
    raise ValueError(
        f"unknown bearing_type {bearing_type!r}; use 'ball' or 'roller' "
        f"(aliases: {sorted(_BALL_ALIASES | _ROLLER_ALIASES)})"
    )


def equivalent_dynamic_load(radial_load: float, axial_load: float = 0.0,
                            x_factor: float = 1.0, y_factor: float = 0.0) -> float:
    """Equivalent dynamic bearing load P = X*Fr + Y*Fa (same unit as inputs)."""
    fr = _non_negative("radial_load", radial_load)
    fa = _non_negative("axial_load", axial_load)
    x = _non_negative("x_factor", x_factor)
    y = _non_negative("y_factor", y_factor)
    p = x * fr + y * fa
    if p <= 0:
        raise ValueError("equivalent dynamic load must be positive; check loads/factors")
    return p


def basic_rating_life_mrev(dynamic_capacity: float, equivalent_load: float,
                           bearing_type: str = "ball") -> float:
    """L10 basic rating life in millions of revolutions: (C/P)**p."""
    c = _positive("dynamic_capacity", dynamic_capacity)
    p_load = _positive("equivalent_load", equivalent_load)
    return (c / p_load) ** life_exponent(bearing_type)


def reliability_factor(reliability_percent: float = 90.0) -> float:
    """ISO 281 reliability factor a1 for 90-99% reliability.

    Exact table values are returned at 90/95/96/97/98/99%; values in
    between are linearly interpolated.
    """
    r = float(reliability_percent)
    if not math.isfinite(r) or not (90.0 <= r <= 99.0):
        raise ValueError("reliability_percent must be between 90 and 99")
    for (r0, a0), (r1, a1) in zip(_RELIABILITY_TABLE, _RELIABILITY_TABLE[1:]):
        if r0 <= r <= r1:
            if r == r0:
                return a0
            if r == r1:
                return a1
            return a0 + (a1 - a0) * (r - r0) / (r1 - r0)
    return _RELIABILITY_TABLE[-1][1]  # pragma: no cover


def modified_rating_life_mrev(dynamic_capacity: float, equivalent_load: float,
                              bearing_type: str = "ball",
                              reliability_percent: float = 90.0,
                              a_iso: float = 1.0) -> float:
    """Modified rating life Lnm = a1 * a_iso * L10, in million revolutions."""
    a = _positive("a_iso", a_iso)
    return (reliability_factor(reliability_percent) * a
            * basic_rating_life_mrev(dynamic_capacity, equivalent_load, bearing_type))


def hours_from_mrev(life_mrev: float, speed_rpm: float) -> float:
    """Convert life in million revolutions to operating hours at ``speed_rpm``."""
    life = _positive("life_mrev", life_mrev)
    n = _positive("speed_rpm", speed_rpm)
    return life * 1_000_000.0 / (60.0 * n)


# Descriptive alias.
life_hours = hours_from_mrev


def mrev_from_hours(hours: float, speed_rpm: float) -> float:
    """Convert operating hours at ``speed_rpm`` to million revolutions."""
    h = _positive("hours", hours)
    n = _positive("speed_rpm", speed_rpm)
    return h * 60.0 * n / 1_000_000.0


def required_capacity_for_mrev(equivalent_load: float, desired_life_mrev: float,
                               bearing_type: str = "ball",
                               reliability_percent: float = 90.0,
                               a_iso: float = 1.0) -> float:
    """Dynamic capacity C required for a desired (modified) life in Mrev."""
    p_load = _positive("equivalent_load", equivalent_load)
    life = _positive("desired_life_mrev", desired_life_mrev)
    a = _positive("a_iso", a_iso)
    factor = reliability_factor(reliability_percent) * a
    return p_load * (life / factor) ** (1.0 / life_exponent(bearing_type))


def required_dynamic_capacity(equivalent_load: float, desired_hours: float,
                              speed_rpm: float, bearing_type: str = "ball",
                              reliability_percent: float = 90.0,
                              a_iso: float = 1.0) -> float:
    """Dynamic capacity C required for a desired life in operating hours."""
    return required_capacity_for_mrev(
        equivalent_load, mrev_from_hours(desired_hours, speed_rpm),
        bearing_type, reliability_percent, a_iso)


def static_safety_factor(static_capacity: float, equivalent_static_load: float) -> float:
    """Static safety factor s0 = C0 / P0."""
    return (_positive("static_capacity", static_capacity)
            / _positive("equivalent_static_load", equivalent_static_load))


@dataclass(frozen=True)
class BearingLife:
    bearing_type: str
    exponent: float
    dynamic_capacity: float
    equivalent_load: float
    reliability_percent: float
    reliability_factor: float
    a_iso: float
    l10_mrev: float
    modified_life_mrev: float
    speed_rpm: float | None = None
    l10_hours: float | None = None
    modified_life_hours: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def calculate(dynamic_capacity: float, equivalent_load: float | None = None,
              *, radial_load: float | None = None, axial_load: float = 0.0,
              x_factor: float = 1.0, y_factor: float = 0.0,
              bearing_type: str = "ball", speed_rpm: float | None = None,
              reliability_percent: float = 90.0, a_iso: float = 1.0) -> BearingLife:
    """Full calculation. Give either ``equivalent_load`` or radial/axial loads."""
    if equivalent_load is None:
        if radial_load is None:
            raise ValueError("provide equivalent_load or radial_load")
        equivalent_load = equivalent_dynamic_load(radial_load, axial_load,
                                                  x_factor, y_factor)
    c = _positive("dynamic_capacity", dynamic_capacity)
    p_load = _positive("equivalent_load", equivalent_load)
    a = _positive("a_iso", a_iso)
    a1 = reliability_factor(reliability_percent)
    l10 = basic_rating_life_mrev(c, p_load, bearing_type)
    modified = a1 * a * l10
    l10_h = modified_h = None
    if speed_rpm is not None:
        l10_h = hours_from_mrev(l10, speed_rpm)
        modified_h = hours_from_mrev(modified, speed_rpm)
    return BearingLife(
        bearing_type=str(bearing_type).strip().lower(),
        exponent=life_exponent(bearing_type),
        dynamic_capacity=c, equivalent_load=p_load,
        reliability_percent=float(reliability_percent), reliability_factor=a1,
        a_iso=a, l10_mrev=l10, modified_life_mrev=modified,
        speed_rpm=None if speed_rpm is None else float(speed_rpm),
        l10_hours=l10_h, modified_life_hours=modified_h)


def _emit(data: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        for key, value in data.items():
            if value is not None:
                print(f"{key}: {value:.6g}" if isinstance(value, float)
                      else f"{key}: {value}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bearinglifekit",
        description="Rolling bearing L10 / modified rating-life calculator.")
    parser.add_argument("--version", action="version",
                        version=f"BearingLifeKit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--type", dest="bearing_type", default="ball",
                        choices=["ball", "roller"], help="bearing type (default ball)")
        sp.add_argument("--json", action="store_true", help="output JSON")

    life = sub.add_parser("life", help="L10 and modified life from C and P")
    life.add_argument("--capacity", type=float, required=True, help="dynamic rating C")
    life.add_argument("--load", type=float, help="equivalent dynamic load P")
    life.add_argument("--radial", type=float, help="radial load Fr (instead of --load)")
    life.add_argument("--axial", type=float, default=0.0, help="axial load Fa")
    life.add_argument("--x", type=float, default=1.0, help="radial factor X")
    life.add_argument("--y", type=float, default=0.0, help="axial factor Y")
    life.add_argument("--rpm", type=float, help="speed in rpm, to also report hours")
    life.add_argument("--reliability", type=float, default=90.0,
                      help="reliability %% (90-99, default 90)")
    life.add_argument("--a-iso", type=float, default=1.0, help="life modification factor")
    common(life)

    hours = sub.add_parser("hours", help="million revolutions -> hours")
    hours.add_argument("--mrev", type=float, required=True)
    hours.add_argument("--rpm", type=float, required=True)
    hours.add_argument("--json", action="store_true")

    mrev = sub.add_parser("mrev", help="hours -> million revolutions")
    mrev.add_argument("--hours", type=float, required=True)
    mrev.add_argument("--rpm", type=float, required=True)
    mrev.add_argument("--json", action="store_true")

    equiv = sub.add_parser("equivalent", help="P = X*Fr + Y*Fa")
    equiv.add_argument("--radial", type=float, required=True)
    equiv.add_argument("--axial", type=float, default=0.0)
    equiv.add_argument("--x", type=float, default=1.0)
    equiv.add_argument("--y", type=float, default=0.0)
    equiv.add_argument("--json", action="store_true")

    rel = sub.add_parser("reliability", help="reliability factor a1")
    rel.add_argument("--percent", type=float, required=True)
    rel.add_argument("--json", action="store_true")

    req = sub.add_parser("required", help="required dynamic capacity C")
    req.add_argument("--load", type=float, required=True)
    req.add_argument("--hours", type=float, required=True)
    req.add_argument("--rpm", type=float, required=True)
    req.add_argument("--reliability", type=float, default=90.0)
    req.add_argument("--a-iso", type=float, default=1.0)
    common(req)

    safety = sub.add_parser("safety", help="static safety factor C0/P0")
    safety.add_argument("--static-capacity", type=float, required=True)
    safety.add_argument("--static-load", type=float, required=True)
    safety.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "life":
            result = calculate(
                args.capacity, args.load, radial_load=args.radial,
                axial_load=args.axial, x_factor=args.x, y_factor=args.y,
                bearing_type=args.bearing_type, speed_rpm=args.rpm,
                reliability_percent=args.reliability, a_iso=args.a_iso)
            _emit(result.to_dict(), args.json)
        elif args.command == "hours":
            _emit({"life_mrev": args.mrev, "speed_rpm": args.rpm,
                   "hours": hours_from_mrev(args.mrev, args.rpm)}, args.json)
        elif args.command == "mrev":
            _emit({"hours": args.hours, "speed_rpm": args.rpm,
                   "life_mrev": mrev_from_hours(args.hours, args.rpm)}, args.json)
        elif args.command == "equivalent":
            _emit({"equivalent_load": equivalent_dynamic_load(
                args.radial, args.axial, args.x, args.y)}, args.json)
        elif args.command == "reliability":
            _emit({"reliability_percent": args.percent,
                   "reliability_factor": reliability_factor(args.percent)}, args.json)
        elif args.command == "required":
            _emit({"required_dynamic_capacity": required_dynamic_capacity(
                args.load, args.hours, args.rpm, args.bearing_type,
                args.reliability, args.a_iso)}, args.json)
        elif args.command == "safety":
            _emit({"static_safety_factor": static_safety_factor(
                args.static_capacity, args.static_load)}, args.json)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
