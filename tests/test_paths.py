import unittest

from harness.paths import PathError, first_match, matches, normalize_path, normalize_pattern


class NormalizeTests(unittest.TestCase):
    def test_normalizes_separators_and_dots(self):
        self.assertEqual(normalize_path("./src//app.py"), "src/app.py")
        self.assertEqual(normalize_path("src\\pkg\\mod.py"), "src/pkg/mod.py")

    def test_rejects_unsafe_paths(self):
        for bad in ["", "   ", "/etc/passwd", "C:/Windows", "c:\\x", "../secret", "src/../../x", ".", "./"]:
            with self.subTest(bad=bad):
                with self.assertRaises(PathError):
                    normalize_path(bad)

    def test_rejects_non_strings(self):
        for bad in [None, 3, ["a"]]:
            with self.assertRaises(PathError):
                normalize_path(bad)

    def test_patterns_follow_same_rules(self):
        self.assertEqual(normalize_pattern("./src/**"), "src/**")
        with self.assertRaises(PathError):
            normalize_pattern("../**")


class MatchTests(unittest.TestCase):
    CASES = [
        ("src/**", "src/app.py", True),
        ("src/**", "src/a/b/c.py", True),
        ("src/**", "src", False),
        ("src/**", "srcx/app.py", False),
        ("src/*.py", "src/app.py", True),
        ("src/*.py", "src/sub/app.py", False),
        ("**/*.py", "app.py", True),
        ("**/*.py", "a/b/app.py", True),
        ("**/*.py", "a/b/app.txt", False),
        ("docs/**/index.md", "docs/index.md", True),
        ("docs/**/index.md", "docs/a/b/index.md", True),
        ("src/app.py", "src/app.py", True),
        ("src/app.py", "src/app.pyc", False),
        ("file?.txt", "file1.txt", True),
        ("file?.txt", "file10.txt", False),
        ("a.b", "aXb", False),  # dots are literal, not regex wildcards
        ("**", "anything/at/all", True),
    ]

    def test_cases(self):
        for pattern, path, expected in self.CASES:
            with self.subTest(pattern=pattern, path=path):
                self.assertIs(matches(path, pattern), expected)

    def test_first_match_returns_pattern(self):
        self.assertEqual(first_match("src/app.py", ["docs/**", "src/**"]), "src/**")
        self.assertIsNone(first_match("README.md", ["docs/**", "src/**"]))


if __name__ == "__main__":
    unittest.main()
