import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.runner import ValidationError, load_task


class TaskValidationTests(unittest.TestCase):
    def test_rejects_missing_task_type(self):
        with self.assertRaises(ValidationError):
            load_task({"input_file": "data/example.csv"}, ROOT)

    def test_rejects_unnamed_columns_in_schema(self):
        task = {
            "task_type": "volcano_label",
            "input_file": "data/example.csv",
            "columns": {"feature": "Unnamed: 0"},
        }
        with self.assertRaises(ValidationError):
            load_task(task, ROOT)

    def test_applies_reproducible_defaults(self):
        task = load_task(
            {"task_type": "kegg_bubble", "input_file": "data/example.csv"},
            ROOT,
        )
        self.assertEqual(task["parameters"]["alpha"], 0.05)
        self.assertEqual(task["parameters"]["correction"], "BH")
        self.assertEqual(task["parameters"]["top_n"], 20)

    def test_rejects_invalid_alpha(self):
        with self.assertRaises(ValidationError):
            load_task({"task_type": "volcano_label", "input_file": "data/example.csv", "parameters": {"alpha": 1}}, ROOT)


if __name__ == "__main__":
    unittest.main()
