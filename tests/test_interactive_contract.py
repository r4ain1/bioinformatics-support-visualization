import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class InteractiveContractTests(unittest.TestCase):
    def setUp(self):
        self.skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_skill_lists_all_interactive_task_choices(self):
        for task_type in ["olink", "kegg_bubble", "volcano_label", "kmeans_trend", "mfuzz_enrichment"]:
            self.assertIn(task_type, self.skill)

    def test_skill_requires_summary_confirmation_before_execution(self):
        self.assertIn("confirmation", self.skill)
        self.assertIn("Summarize the resolved task", self.skill)

    def test_reference_documents_task_specific_questions(self):
        reference = (ROOT / "references" / "interactive-questions.md").read_text(encoding="utf-8")
        for task_type in ["olink", "kegg_bubble", "volcano_label", "kmeans_trend", "mfuzz_enrichment"]:
            self.assertIn(task_type, reference)
        self.assertIn("Class", reference)
        self.assertIn("Do not read `requirement.txt`", reference)

    def test_readme_contains_interactive_prompt(self):
        self.assertIn("Minimal prompt", self.readme)
        self.assertIn("select a task type", self.readme)

    def test_skill_documents_visual_quality_contract(self):
        visual = (ROOT / "references" / "visual-style.md").read_text(encoding="utf-8")
        self.assertIn("300 DPI", visual)
        self.assertIn("collision", visual)
        self.assertIn("Display-only guide lines", visual)
        self.assertIn("visual-style.md", self.skill)


if __name__ == "__main__":
    unittest.main()
