import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.runner import run_task


class ExampleExecutionTests(unittest.TestCase):
    def test_all_synthetic_examples_produce_contract(self):
        for case in sorted((ROOT / "examples").iterdir()):
            if not case.is_dir():
                continue
            with self.subTest(case=case.name), tempfile.TemporaryDirectory() as tmp:
                output = run_task(case / "task.yaml", case, Path(tmp) / "output")
                self.assertTrue((output / "run_log.json").exists())
                self.assertTrue((output / "parameters.yaml").exists())
                self.assertTrue(any((output / "figures").glob("*.png")))
                self.assertTrue(any((output / "figures").glob("*.pdf")))
                self.assertTrue(any((output / "tables").glob("*.csv")))
                self.assertEqual(json.loads((output / "run_log.json").read_text(encoding="utf-8"))["status"], "success")


if __name__ == "__main__":
    unittest.main()
