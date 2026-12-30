import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bearinglifekit import (  # noqa: E402
    basic_rating_life_mrev, calculate, equivalent_dynamic_load, hours_from_mrev,
    life_exponent, life_hours, main, modified_rating_life_mrev, mrev_from_hours,
    reliability_factor, required_capacity_for_mrev, required_dynamic_capacity,
    static_safety_factor,
)


class TestExponentAndLoad(unittest.TestCase):
    def test_ball_exponent(self):
        self.assertEqual(life_exponent("ball"), 3.0)

    def test_roller_exponent(self):
        self.assertAlmostEqual(life_exponent("roller"), 10 / 3)

    def test_exponent_alias_and_case(self):
        self.assertEqual(life_exponent(" Deep-Groove "), 3.0)
        self.assertAlmostEqual(life_exponent("tapered"), 10 / 3)

    def test_exponent_unknown(self):
        with self.assertRaises(ValueError):
            life_exponent("plain")

    def test_equivalent_radial_only(self):
        self.assertEqual(equivalent_dynamic_load(5.0), 5.0)

    def test_equivalent_combined(self):
        self.assertAlmostEqual(equivalent_dynamic_load(4.0, 2.0, 0.56, 1.6), 5.44)

    def test_equivalent_zero_raises(self):
        with self.assertRaises(ValueError):
            equivalent_dynamic_load(0.0)

    def test_equivalent_negative_raises(self):
        with self.assertRaises(ValueError):
            equivalent_dynamic_load(-1.0)


class TestLife(unittest.TestCase):
    def test_ball_l10(self):
        # (20/2)^3 = 1000 Mrev
        self.assertAlmostEqual(basic_rating_life_mrev(20.0, 2.0, "ball"), 1000.0)

    def test_roller_l10(self):
        self.assertAlmostEqual(basic_rating_life_mrev(20.0, 2.0, "roller"),
                               10 ** (10 / 3))

    def test_l10_equal_capacity_load(self):
        self.assertAlmostEqual(basic_rating_life_mrev(7.5, 7.5), 1.0)

    def test_l10_invalid(self):
        for c, p in [(0, 1), (1, 0), (-1, 1), (float("inf"), 1)]:
            with self.assertRaises(ValueError):
                basic_rating_life_mrev(c, p)

    def test_hours_from_mrev(self):
        # 100 Mrev at 1000 rpm = 100e6 / 60000 h
        self.assertAlmostEqual(hours_from_mrev(100.0, 1000.0), 100e6 / 60000)

    def test_life_hours_alias(self):
        self.assertEqual(life_hours(10.0, 500.0), hours_from_mrev(10.0, 500.0))

    def test_mrev_from_hours(self):
        self.assertAlmostEqual(mrev_from_hours(1000.0, 1500.0), 90.0)

    def test_hours_mrev_round_trip(self):
        self.assertAlmostEqual(mrev_from_hours(hours_from_mrev(123.4, 876.0), 876.0), 123.4)

    def test_hours_invalid_speed(self):
        with self.assertRaises(ValueError):
            hours_from_mrev(10.0, 0.0)


class TestReliabilityAndModified(unittest.TestCase):
    def test_reliability_table(self):
        for pct, factor in [(90, 1.0), (95, 0.62), (96, 0.53),
                            (97, 0.44), (98, 0.33), (99, 0.21)]:
            self.assertEqual(reliability_factor(pct), factor)

    def test_reliability_interpolation(self):
        self.assertAlmostEqual(reliability_factor(95.5), (0.62 + 0.53) / 2)

    def test_reliability_out_of_range(self):
        for pct in (89.9, 99.1):
            with self.assertRaises(ValueError):
                reliability_factor(pct)

    def test_modified_life(self):
        self.assertAlmostEqual(
            modified_rating_life_mrev(20.0, 2.0, "ball", 95.0, 2.0), 1000 * 0.62 * 2)

    def test_modified_default_equals_l10(self):
        self.assertAlmostEqual(modified_rating_life_mrev(20.0, 2.0), 1000.0)


class TestRequiredAndSafety(unittest.TestCase):
    def test_required_for_mrev(self):
        self.assertAlmostEqual(required_capacity_for_mrev(2.0, 1000.0, "ball"), 20.0)

    def test_required_hours_round_trip(self):
        c = required_dynamic_capacity(3.0, 20000.0, 1500.0, "roller", 95.0)
        life_h = hours_from_mrev(
            modified_rating_life_mrev(c, 3.0, "roller", 95.0), 1500.0)
        self.assertAlmostEqual(life_h, 20000.0, places=6)

    def test_static_safety(self):
        self.assertAlmostEqual(static_safety_factor(15.0, 5.0), 3.0)

    def test_static_safety_invalid(self):
        with self.assertRaises(ValueError):
            static_safety_factor(15.0, 0.0)


class TestCalculate(unittest.TestCase):
    def test_calculate_with_load_and_rpm(self):
        r = calculate(20.0, 2.0, speed_rpm=1000.0)
        self.assertAlmostEqual(r.l10_mrev, 1000.0)
        self.assertAlmostEqual(r.l10_hours, 1000e6 / 60000)
        self.assertEqual(r.exponent, 3.0)

    def test_calculate_from_radial_axial(self):
        r = calculate(20.0, radial_load=4.0, axial_load=2.0, x_factor=0.56, y_factor=1.6)
        self.assertAlmostEqual(r.equivalent_load, 5.44)
        self.assertIsNone(r.l10_hours)

    def test_calculate_missing_load(self):
        with self.assertRaises(ValueError):
            calculate(20.0)

    def test_calculate_to_dict(self):
        d = calculate(20.0, 2.0, bearing_type="roller", reliability_percent=99.0).to_dict()
        self.assertEqual(d["bearing_type"], "roller")
        self.assertEqual(d["reliability_factor"], 0.21)


class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_life_json(self):
        code, out, _ = self.run_cli(
            ["life", "--capacity", "20", "--load", "2", "--rpm", "1000", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["l10_mrev"], 1000.0)

    def test_cli_hours(self):
        code, out, _ = self.run_cli(["hours", "--mrev", "90", "--rpm", "1500", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["hours"], 1000.0)

    def test_cli_equivalent_and_reliability(self):
        code, out, _ = self.run_cli(["equivalent", "--radial", "4", "--axial", "2",
                                     "--x", "0.56", "--y", "1.6", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["equivalent_load"], 5.44)
        code, out, _ = self.run_cli(["reliability", "--percent", "95", "--json"])
        self.assertEqual(json.loads(out)["reliability_factor"], 0.62)

    def test_cli_required_and_safety(self):
        code, out, _ = self.run_cli(["required", "--load", "2", "--hours", "16666.6667",
                                     "--rpm", "1000", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["required_dynamic_capacity"], 20.0, places=3)
        code, out, _ = self.run_cli(["safety", "--static-capacity", "15",
                                     "--static-load", "5", "--json"])
        self.assertEqual(json.loads(out)["static_safety_factor"], 3.0)

    def test_cli_error_returns_2(self):
        code, _, err = self.run_cli(["life", "--capacity", "0", "--load", "2"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
