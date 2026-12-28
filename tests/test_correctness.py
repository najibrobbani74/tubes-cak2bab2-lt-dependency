import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.correctness import run_correctness  # noqa: E402

DEFAULT_SEED = 103042580006


class CorrectnessTest(unittest.TestCase):
    def test_all_cases_match(self) -> None:
        rows, ok = run_correctness(DEFAULT_SEED)
        self.assertTrue(ok, [row for row in rows if not row["match"]])
        self.assertGreaterEqual(len(rows), 8)

    def test_recursive_and_iterative_identical(self) -> None:
        rows, _ = run_correctness(DEFAULT_SEED)
        for row in rows:
            self.assertTrue(row["match"], row)
            self.assertGreater(row["result_size"], -1)


if __name__ == "__main__":
    unittest.main()
