"""Stack detection reports declarations only and never hides what it could not read."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/bug-solver-pro"
sys.path.insert(0, str(SKILL / "scripts"))
from detect_stack import RULES, declared_dependencies, detect


class DetectStackTests(unittest.TestCase):
    def slugs(self, files):
        with tempfile.TemporaryDirectory() as directory:
            for name, text in files.items():
                path = Path(directory) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            result = detect(directory)
        return {row["framework"] for row in result["frameworks"]}, result

    def test_each_manifest_format_is_recognized(self):
        cases = [
            ("package.json", '{"dependencies":{"next":"15","react":"19"}}', {"nextjs", "react"}),
            ("package.json", '{"devDependencies":{"@sveltejs/kit":"2","svelte":"5"}}', {"sveltekit", "svelte"}),
            ("requirements.txt", "Django==5.2\n# flask\ncelery>=5\n", {"django"}),
            ("requirements-dev.txt", "fastapi[standard]>=0.1\n", {"fastapi"}),
            ("pyproject.toml", '[project]\ndependencies = [\n  "fastapi[standard]>=0.110",\n]\n', {"fastapi"}),
            ("pyproject.toml", '[tool.poetry.dependencies]\nFlask = "^3"\n', {"flask"}),
            ("setup.cfg", "[options]\ninstall_requires =\n    django>=5\n", {"django"}),
            ("composer.json", '{"require":{"laravel/framework":"^12"}}', {"laravel"}),
            ("composer.json", '{"require":{"symfony/framework-bundle":"^7"}}', {"symfony"}),
            ("pom.xml", "<dependency><groupId>org.springframework.boot</groupId></dependency>", {"spring"}),
            ("build.gradle", "plugins { id 'org.springframework.boot' version '3.4.0' }", {"spring"}),
            ("build.gradle.kts", 'implementation("org.springframework:spring-web:6.2")', {"spring"}),
            ("App.csproj", '<Project Sdk="Microsoft.NET.Sdk.Web"></Project>', {"aspnet-core"}),
            ("go.mod", "module example.com/a\nrequire (\n\tgithub.com/labstack/echo/v4 v4.12.0\n)\n", {"echo"}),
            ("go.mod", "module example.com/a\nrequire github.com/gin-gonic/gin v1.10.0\n", {"gin"}),
            ("Cargo.toml", '[dependencies]\naxum = "0.8"\n', {"axum"}),
            ("Cargo.toml", '[dependencies.actix-web]\nversion = "4"\n', {"actix-web"}),
            ("Cargo.toml", "[dependencies]\naxum.workspace = true\n", {"axum"}),
            ("dev-requirements.txt", "flask\n", {"flask"}),
            ("requirements/prod.txt", "django==5\n", {"django"}),
            ("Data.csproj", '<PackageReference Include="Microsoft.EntityFrameworkCore.SqlServer" />', {"aspnet-core"}),
            ("build.gradle", "sources = 'src/**/*.java'\nimplementation 'org.springframework.boot:x:3'\n", {"spring"}),
            ("gems.rb", "gem 'rails'\n", {"rails"}),
            ("Gemfile", "source 'https://rubygems.org'\ngem 'rails', '~> 8.0'\n", {"rails"}),
        ]
        for name, text, expected in cases:
            with self.subTest(name=name, text=text):
                self.assertEqual(self.slugs({name: text})[0], expected)

    def test_similar_names_and_comments_are_not_detected(self):
        cases = [
            ("package.json", '{"dependencies":{"react-dom-helpers":"1","express-rate-limit":"7"}}'),
            ("requirements.txt", "django-filter==24\n#django\n"),
            ("pom.xml", "<!-- <groupId>org.springframework</groupId> -->"),
            ("App.csproj", '<Project Sdk="Microsoft.NET.Sdk"></Project>'),
            ("Gemfile", "# gem 'rails'\ngem 'rails-i18n'\n"),
            ("go.mod", "module example.com/a\n// github.com/gin-gonic/gin v1.0.0\n"),
            ("go.mod", "module example.com/a\nrequire (\n\tgithub.com/gin-gonic/gin v1.9.0 // indirect\n)\n"),
            ("build.gradle", "/*\nimplementation 'org.springframework.boot:x:3'\n*/\n"),
            ("docs/notes.txt", "django\n"),
            ("Cargo.toml", '[dependencies]\naxum-extra = "0.10"\n'),
        ]
        for name, text in cases:
            with self.subTest(name=name):
                self.assertEqual(self.slugs({name: text})[0], set())

    def test_monorepo_is_combined_and_installed_packages_are_skipped(self):
        found, result = self.slugs({
            "apps/web/package.json": '{"dependencies":{"vue":"3"}}',
            "services/api/requirements.txt": "flask\n",
            "apps/web/node_modules/x/package.json": '{"dependencies":{"express":"4"}}',
        })
        self.assertEqual(found, {"vue", "flask"})
        self.assertEqual({row["language"] for row in result["languages"]}, {"javascript-typescript", "python"})

    def test_unreadable_manifest_is_reported_instead_of_looking_empty(self):
        _, result = self.slugs({"package.json": "{broken"})
        self.assertEqual([row["manifest"] for row in result["unreadable"]], ["package.json"])

    def test_hostile_manifests_are_read_in_linear_time(self):
        size = 200_000
        cases = {
            "requirements.txt": "\n" * size, "pyproject.toml": "\n" * size + '"a' + " " * size, "setup.cfg": " \n" * size,
            "Gemfile": "\n" * size, "go.mod": "\n" * size + "a." * size, "pom.xml": "<!--" * size,
            "Cargo.toml": '"a[' * size, "build.gradle": "\n /*" * size, "App.csproj": "Sdk" + " " * size,
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                start = time.perf_counter()
                declared_dependencies(name, text)
                self.assertLess(time.perf_counter() - start, 5)

    def test_deeply_nested_json_is_reported(self):
        found, result = self.slugs({"package.json": "[" * 200_000, "api/requirements.txt": "flask\n"})
        self.assertEqual(found, {"flask"})
        self.assertEqual([row["manifest"] for row in result["unreadable"]], ["package.json"])

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "Needs a user that file permissions restrict")
    def test_locked_subfolder_does_not_hide_the_rest(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "package.json").write_text('{"dependencies":{"express":"5"}}')
            locked = Path(directory) / "locked"
            locked.mkdir()
            locked.chmod(0)
            try:
                result = detect(directory)
            finally:
                locked.chmod(0o700)
        self.assertEqual([row["framework"] for row in result["frameworks"]], ["express"])
        self.assertEqual([row["manifest"] for row in result["unreadable"]], ["locked/"])

    def test_rules_match_the_bundled_modules_exactly(self):
        modules = {(path.parents[2].name, path.parent.name)
                   for path in (SKILL / "references/languages").glob("*/frameworks/*/playbook.md")}
        self.assertEqual({(language, slug) for language, rules in RULES.items() for slug in rules}, modules)

    def test_cli_paths_resolve_and_missing_directory_fails(self):
        with tempfile.TemporaryDirectory(prefix="stack project ") as directory:
            (Path(directory) / "Gemfile").write_text("gem 'rails'\n")
            command = [sys.executable, "-B", str(SKILL / "scripts/detect_stack.py")]
            done = subprocess.run(command + ["--json"], cwd=directory, capture_output=True, text=True, check=True)
            result = json.loads(done.stdout)
            for resource in result["frameworks"][0]["read"].values():
                self.assertTrue((SKILL / resource).is_file())
            for name in ("guide", "libraries"):
                self.assertTrue((SKILL / result["languages"][0][name]).is_file())
            failed = subprocess.run(command + [str(Path(directory) / "missing")], capture_output=True, text=True)
            self.assertEqual((failed.returncode, failed.stdout), (2, ""))


if __name__ == "__main__":
    unittest.main()
