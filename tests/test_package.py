"""Package integrity checks. These tests do not evaluate model output or slide quality."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("write-presentation", "write-research-slides")

class PresentationPackageTests(unittest.TestCase):
    def test_skill_entrypoint_names_and_metadata(self):
        for name in NAMES:
            with self.subTest(name=name):
                path = ROOT / "skills" / name / "SKILL.md"
                text = path.read_text(encoding="utf-8")
                front = text.split("---", 2)[1]
                self.assertRegex(front, rf"(?m)^name: {name}$")
                self.assertRegex(front, r"(?m)^description: .+")
                self.assertNotIn("TODO", text)
                self.assertLess(len(name), 64)
                self.assertIn(f'${name}', (path.parent / "agents/openai.yaml").read_text(encoding="utf-8"))

    def test_relative_links_and_dependency(self):
        for file in (ROOT / "skills").rglob("*.md"):
            with self.subTest(file=file.relative_to(ROOT).as_posix()):
                text = file.read_text(encoding="utf-8")
                for target in re.findall(r"\]\(([^)]+)\)", text):
                    if target.startswith(("https://", "http://", "#")):
                        continue
                    path = (file.parent / target.split("#", 1)[0]).resolve()
                    self.assertTrue(path.is_relative_to(ROOT))
                    self.assertTrue(path.exists(), target)
        base = (ROOT / "skills/write-presentation/SKILL.md").read_text(encoding="utf-8")
        academic = (ROOT / "skills/write-research-slides/SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(base.count("../write-research-slides/SKILL.md"), 1)
        self.assertEqual(academic.count("../write-presentation/SKILL.md"), 1)

    def test_exact_common_license_and_output_policy(self):
        license_bytes = (ROOT / "LICENSE").read_bytes()
        permission = (ROOT / "OUTPUT-PERMISSION.md").read_bytes()
        self.assertIn(b"GNU AFFERO GENERAL PUBLIC LICENSE", license_bytes)
        for name in NAMES:
            parent = ROOT / "skills" / name
            self.assertEqual((parent / "LICENSE").read_bytes(), license_bytes)
            self.assertEqual((parent / "OUTPUT-PERMISSION.md").read_bytes(), permission)
            self.assertIn("Xpotato.net / Xpotato1024", (parent / "NOTICE").read_text(encoding="utf-8"))

    def test_compatibility_mapping_and_unverified_release(self):
        doc = json.loads((ROOT / "compatibility.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["distribution_status"], "source_only_not_released")
        expected = {}
        for name in NAMES:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            version = re.search(r'(?m)^  version: "([^"]+)"$', text.split("---", 2)[1])
            self.assertIsNotNone(version)
            expected[name] = version.group(1)
        self.assertEqual(doc["proposed_pair"], expected)
        self.assertNotEqual(expected[NAMES[0]], expected[NAMES[1]])
        self.assertEqual(doc["dependency"]["base"], NAMES[0])
        self.assertEqual(doc["dependency"]["specialization"], NAMES[1])
        self.assertIs(doc["dependency"]["required"], True)
        self.assertTrue((ROOT / doc["dependency"]["entrypoint"]).is_file())
        self.assertEqual(doc["evaluation_status"]["official_release"], "not_released")
        self.assertEqual(doc["evaluation_status"]["actual_host_installation"], "not_run")
        self.assertEqual(doc["evaluation_status"]["actual_ai_environment_automatic_selection"], "not_run")
        self.assertEqual(doc["evaluation_status"]["actual_slide_render"], "not_run")
        self.assertEqual(doc["evaluation_status"]["actual_real_artifact_compatibility"], "not_run")
        self.assertEqual(doc["evaluation_status"]["independent_reader_reconstruction"], "not_run")

    def test_fixture_is_planned_and_non_evidentiary(self):
        doc = json.loads((ROOT / "tests/fixtures/cases.json").read_text(encoding="utf-8"))
        self.assertIs(doc["synthetic"], True)
        self.assertEqual(doc["execution"], "planned-only")
        seen = set()
        for case in doc["cases"]:
            self.assertNotIn(case["id"], seen)
            seen.add(case["id"])
            if case["mode"] == "general":
                self.assertEqual(case["expected"], [NAMES[0]])
            elif case["mode"] == "academic":
                self.assertEqual(case["expected"], list(NAMES))
            else:
                self.assertEqual(case["expected"], [])
            if case.get("research_result_available") is False:
                self.assertTrue(case["forbid_result_graph"])
            if case["id"] == "G04":
                self.assertEqual(case["shared_context"], ["shared", "unshared", "unknown"])
                self.assertEqual(case["delivery_modes"], ["presented_with_speaker", "standalone_handout"])
                self.assertEqual(case["reader_reconstruction_by_mode"], "planned_only")
            if case["id"] in ("G02", "A03"):
                review = case["planned_real_artifact_evaluation"]
                self.assertIs(review["source_and_output_exact_versions_required"], True)
                self.assertIs(review["before_after_render_review_required"], True)
                self.assertIs(review["non_author_reader_reconstruction_required"], True)
                self.assertEqual(review["execution"], "not_run")
            if "oral_budget_s" in case:
                self.assertLess(case["planned_content_s"], case["oral_budget_s"])
                self.assertFalse(case["rehearsal_measured"])
        self.assertEqual(seen, {"G01", "G02", "G03", "G04", "A01", "A02", "A03", "X01"})

if __name__ == "__main__":
    unittest.main()
