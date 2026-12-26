"""Check metadata/license invariants and behavior after artifact extraction."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_release import build_release
from check_package import check_package


class PackagingTests(unittest.TestCase):
    def fixture(self, destination):
        root = Path(destination)
        for directory in ("skills", ".claude-plugin", ".github", "assets"):
            shutil.copytree(ROOT / directory, root / directory)
        for filename in ("LICENSE", "README.md", "COMPATIBILITY.md", "CHANGELOG.md", "CODE_OF_CONDUCT.md", "SECURITY.md"):
            shutil.copy2(ROOT / filename, root / filename)
        return root

    def test_tag_must_match_manifest(self):
        version = check_package()["version"]
        self.assertEqual(check_package(tag=f"v{version}")["version"], version)
        with self.assertRaises(ValueError):
            check_package(tag="v999.0.0")

    def test_standalone_license_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            (root / "skills/bug-solver-pro/LICENSE").write_text("different license\n")
            with self.assertRaises(ValueError):
                check_package(root)

    def test_marketplace_source_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            manifest = root / ".claude-plugin/marketplace.json"
            data = json.loads(manifest.read_text())
            data["plugins"][0]["source"] = "./missing-plugin"
            manifest.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                check_package(root)

    def test_stale_routes_and_catalog_lists_are_rejected(self):
        changes = [
            ("skills/bug-solver-pro/SKILL.md", "`references/maintenance/`", "`references/removed-file.md`"),
            ("skills/bug-solver-pro/references/11-symptom-to-cause.md", "`poison-message`", "`renamed-message`"),
            ("README.md", " diagnostic patterns", " other patterns"),
            ("README.md", "assets/hero-dark.svg", "assets/removed.svg"),
            ("skills/bug-solver-pro/references/languages/go/guide.md", "## Commands that settle a question", "## Commands"),
            ("skills/bug-solver-pro/references/languages/ruby/libraries.md", "[Docs](https://", "[Docs](http://"),
        ]
        for name, before, after in changes:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                root = self.fixture(directory)
                check_package(root)
                path = root / name
                text = path.read_text(encoding="utf-8")
                self.assertIn(before, text)
                path.write_text(text.replace(before, after), encoding="utf-8")
                with self.assertRaises(ValueError):
                    check_package(root)

    def test_extracted_skill_and_plugin_execute_search(self):
        with tempfile.TemporaryDirectory(prefix="bug solver artifacts ") as directory:
            root = Path(directory)
            artifacts = build_release(root / "output")
            self.assertEqual(len(artifacts), 2)
            for index, artifact in enumerate(artifacts):
                extracted = root / f"extracted-{index}"
                with zipfile.ZipFile(artifact) as bundle:
                    self.assertFalse(any("__pycache__" in name or name.endswith(".pyc") for name in bundle.namelist()))
                    bundle.extractall(extracted)
                skill = extracted / ("bug-solver-pro" if index == 0 else "skills/bug-solver-pro")
                self.assertEqual((skill / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
                result = subprocess.run([sys.executable, "-B", str(skill / "scripts/search.py"),
                                         "webhook retry", "--framework", "Spring Boot", "--plan", "--json"],
                                        cwd=root, capture_output=True, text=True, check=True)
                plan = json.loads(result.stdout)
                self.assertEqual(plan["results"][0]["id"], "duplicate-delivery")
                context = plan["framework_context"]
                self.assertEqual(context["framework"], "spring")
                self.assertEqual(context["playbook"],
                                 (skill / context["resources"]["playbook"]).read_text(encoding="utf-8"))
                self.assertEqual(context["boundary_case"],
                                 (skill / context["resources"]["boundary-case"]).read_text(encoding="utf-8"))
                recipe_result = subprocess.run(
                    [sys.executable, "-B", str(skill / "scripts/search.py"),
                     "body signature whitespace", "--json"],
                    cwd=root, capture_output=True, text=True, check=True)
                hit = json.loads(recipe_result.stdout)["framework_matches"]["results"][0]
                self.assertEqual(hit["id"], "express-boundary")
                self.assertEqual(hit["content"],
                                 (skill / hit["references"][0]).read_text(encoding="utf-8").strip())
                if index == 1:
                    # Every relative link in the shipped documents must resolve inside the artifact.
                    check_package(extracted)
                    plugin = json.loads((extracted / ".claude-plugin/plugin.json").read_text())
                    self.assertEqual(plugin["name"], "bug-solver-pro")

    def test_link_out_of_the_standalone_skill_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            entry = root / "skills/bug-solver-pro/SKILL.md"
            entry.write_text(entry.read_text(encoding="utf-8") + "\n[Readme](../../README.md)\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "standalone skill"):
                check_package(root)

    def test_hidden_files_are_not_shipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(Path(directory) / "source")
            (root / "skills/bug-solver-pro/.env").write_text("PRIVATE=fixture\n")
            for artifact in build_release(Path(directory) / "output", root):
                with zipfile.ZipFile(artifact) as bundle:
                    self.assertFalse([name for name in bundle.namelist() if name.endswith(".env")])
                    self.assertTrue([name for name in bundle.namelist() if name.endswith("SKILL.md")])
            with self.assertRaises(ValueError):
                build_release(root / "assets/output", root)

    def test_existing_artifacts_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            artifacts = build_release(directory)
            original = artifacts[0].read_bytes()
            with self.assertRaises(ValueError):
                build_release(directory)
            self.assertEqual(artifacts[0].read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
