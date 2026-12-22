"""Run the native local witness without importing a foreign engine."""

import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class OrderedProducts(unittest.TestCase):
    def test_ordered_products(self):
        with TemporaryDirectory() as directory:
            exe = Path(directory) / "ordered"
            source = Path(__file__).with_suffix(".c")
            subprocess.run(
                ["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                 "-pedantic", str(source), "-o", str(exe)],
                check=True,
            )
            result = subprocess.run([str(exe)], check=True, capture_output=True, text=True)
            self.assertEqual(
                result.stdout.strip(),
                "HHS ordered products: 4096 cases, 16384 negative controls passed\n"
                "Block lift: 4097 cases, 12289 negative controls passed\n"
                "Channel rank: 4096 cases, full=16 relative=14, bound 15 rejected",
            )


if __name__ == "__main__":
    unittest.main()
