"""Acceptance tests for contract C-001.

These tests are part of the contract: they were written before the
implementation and the writer may not modify them (see scope.forbidden_paths).
Each TestCase class maps to one acceptance criterion.
"""

import io
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import semver  # noqa: E402


class TestAC1Parsing(unittest.TestCase):
    def test_core_version(self):
        v = semver.parse("1.2.3")
        self.assertEqual((v.major, v.minor, v.patch), (1, 2, 3))
        self.assertEqual(v.prerelease, ())
        self.assertEqual(v.build, ())

    def test_prerelease_identifiers_are_typed(self):
        v = semver.parse("1.0.0-alpha.1.x-y.0")
        self.assertEqual(v.prerelease, ("alpha", 1, "x-y", 0))

    def test_build_metadata(self):
        v = semver.parse("1.0.0-rc.1+build.007.sha-5114f85")
        self.assertEqual(v.build, ("build", "007", "sha-5114f85"))

    def test_large_numbers(self):
        v = semver.parse("99999999999999999999.0.0")
        self.assertEqual(v.major, 99999999999999999999)

    def test_round_trip(self):
        for text in ["0.0.0", "1.0.0-0A.is.legal", "1.0.0+21AF26D3----117B344092BD", "2.0.0-rc.1+b.2"]:
            self.assertEqual(str(semver.parse(text)), text)


class TestAC2Rejection(unittest.TestCase):
    INVALID = [
        "", "1", "1.2", "1.2.3.4", "01.2.3", "1.02.3", "1.2.03", "v1.2.3", " 1.2.3", "1.2.3 ",
        "1.2.3\n", "1.2.3-", "1.2.3+", "1.2.3-01", "1.2.3-alpha..1", "1.2.3+build..1",
        "1.2.3-alpha_beta", "-1.2.3", "1.2.-3", "a.b.c", "1.2.3-é", "١.٢.٣",
    ]

    def test_invalid_strings_raise_value_error(self):
        for text in self.INVALID:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    semver.parse(text)

    def test_non_string_raises_value_error(self):
        for value in [None, 1, 1.0, b"1.0.0"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    semver.parse(value)


class TestAC3Precedence(unittest.TestCase):
    SPEC_ORDER = [
        "1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta",
        "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0",
        "1.0.1", "1.1.0", "1.10.0", "2.0.0",
    ]

    def test_strictly_increasing(self):
        versions = [semver.parse(t) for t in self.SPEC_ORDER]
        for lower, higher in zip(versions, versions[1:]):
            with self.subTest(lower=str(lower), higher=str(higher)):
                self.assertEqual(semver.compare(lower, higher), -1)
                self.assertEqual(semver.compare(higher, lower), 1)
                self.assertTrue(lower < higher)
                self.assertTrue(higher > lower)

    def test_numeric_identifiers_compare_numerically(self):
        self.assertEqual(semver.compare(semver.parse("1.0.0-2"), semver.parse("1.0.0-10")), -1)

    def test_numeric_before_alphanumeric(self):
        self.assertEqual(semver.compare(semver.parse("1.0.0-99"), semver.parse("1.0.0-a")), -1)

    def test_sort_reverses_shuffled_input(self):
        shuffled = list(reversed(self.SPEC_ORDER))
        self.assertEqual(semver.sort_versions(shuffled), self.SPEC_ORDER)


class TestAC4BuildMetadata(unittest.TestCase):
    def test_build_metadata_ignored_for_precedence(self):
        a, b = semver.parse("1.0.0+a"), semver.parse("1.0.0+b")
        self.assertEqual(semver.compare(a, b), 0)
        self.assertFalse(a < b or b < a)
        self.assertTrue(a <= b and a >= b)

    def test_equality_still_sees_build_metadata(self):
        self.assertNotEqual(semver.parse("1.0.0+a"), semver.parse("1.0.0+b"))
        self.assertEqual(semver.parse("1.0.0+a"), semver.parse("1.0.0+a"))

    def test_sort_is_stable_for_equal_precedence(self):
        self.assertEqual(semver.sort_versions(["1.0.0+b", "1.0.0+a"]), ["1.0.0+b", "1.0.0+a"])


class TestAC5CommandLine(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = semver.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_compare(self):
        self.assertEqual(self.run_main("compare", "1.0.0-alpha", "1.0.0"), (0, "-1\n", ""))
        self.assertEqual(self.run_main("compare", "1.0.0+x", "1.0.0")[1], "0\n")

    def test_sort(self):
        code, out, _ = self.run_main("sort", "1.10.0", "1.2.0", "1.2.0-rc.1")
        self.assertEqual((code, out), (0, "1.2.0-rc.1\n1.2.0\n1.10.0\n"))

    def test_invalid_version_exits_2_with_message(self):
        code, out, err = self.run_main("compare", "1.0", "1.0.0")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("invalid semantic version", err)

    def test_bad_usage_exits_2(self):
        for args in [(), ("compare", "1.0.0"), ("sort",), ("frobnicate", "1.0.0")]:
            with self.subTest(args=args):
                code, out, err = self.run_main(*args)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("usage", err)


if __name__ == "__main__":
    unittest.main()
