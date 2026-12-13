import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "tools" / "extract_flag.py"
SPEC = importlib.util.spec_from_file_location("extract_flag", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ExtractFlagTests(unittest.TestCase):
    def test_extracts_default_flag(self):
        data = b"noise WTCTT2026{heap_uaf_ok} trailing"
        self.assertEqual(MODULE.extract(data), [b"WTCTT2026{heap_uaf_ok}"])

    def test_deduplicates_and_rejects_newline(self):
        flag = b"WTCTT2026{same}"
        data = flag + b"\n" + flag + b" WTCTT2026{broken\nvalue}"
        self.assertEqual(MODULE.extract(data), [flag])

    def test_supports_custom_pattern(self):
        self.assertEqual(
            MODULE.extract(b"FLAG{ok}", rb"FLAG\{[^}]+\}"),
            [b"FLAG{ok}"],
        )


if __name__ == "__main__":
    unittest.main()
