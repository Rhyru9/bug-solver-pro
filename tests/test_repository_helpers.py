"""Real fixture checks for search and history helpers; no external repositories."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "skills/bug-solver-pro/scripts"


@unittest.skipUnless(Path("/bin/bash").exists(), "Optional Bash helpers")
class UsageTests(unittest.TestCase):
    def run_helper(self, symbol, directory):
        return subprocess.run(["/bin/bash", str(SCRIPT_DIR / "find-usages.sh"), symbol, str(directory)],
                              capture_output=True, text=True)

    def test_missing_directory_is_failure_not_no_matches(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_helper("marker", Path(directory) / "missing")
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("(none)", result.stdout)

    def test_symbol_is_literal_not_regular_expression(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "sample.txt").write_text("a.b literal-marker\naXb wrong-marker\n")
            result = self.run_helper("a.b", directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("literal-marker", result.stdout)
            self.assertNotIn("wrong-marker", result.stdout)

    def test_real_no_match_is_success(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_helper("unmatched-marker", directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("(none)", result.stdout)

    def test_credential_like_files_are_not_listed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.txt").write_text("visible-marker\n")
            (root / ".env").write_text("visible-marker\n")
            (root / "credentials.json").write_text("visible-marker\n")
            result = self.run_helper("visible-marker", directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("sample.txt", result.stdout)
            self.assertNotIn(".env", result.stdout)
            self.assertNotIn("credentials.json", result.stdout)

    def run_with_grep(self, root, symbol, tools, **options):
        """Hide rg, so the fallback is tested on every machine."""
        tools = Path(tools)
        for name in ("grep", "awk", "sed", "tr", "mktemp", "rm", "cat", "find", "wc"):
            (tools / name).symlink_to(shutil.which(name))
        return subprocess.run(["/bin/bash", str(SCRIPT_DIR / "find-usages.sh"), symbol, str(root)],
                              capture_output=True, env={**os.environ, "PATH": str(tools), "LC_ALL": "en_US.UTF-8"}, **options)

    def test_exclusions_hold_for_any_case_and_folder_with_both_search_programs(self):
        for backend in ("rg", "grep"):
            if backend == "rg" and not shutil.which("rg"):
                continue
            with self.subTest(backend=backend), tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as tools:
                # The project folder's own name must not exclude everything below it.
                root = Path(directory) / "secret-santa"
                for name in ("app.txt", "Secrets.yaml", "config/secrets/prod.yaml", "prod.env", "server.KEY", ".hidden/x.txt", "a.lock"):
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    (root / name).write_text("marker_symbol\n")
                result = self.run_helper("marker_symbol", root) if backend == "rg" else self.run_with_grep(root, "marker_symbol", tools, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"{root}/app.txt:1:marker_symbol", result.stdout)
                for hidden in ("Secrets.yaml", "prod.yaml", "prod.env", "server.KEY", ".hidden", "a.lock"):
                    self.assertNotIn(hidden, result.stdout)
                self.assertIn("Skipped 2 file(s)", result.stdout)

    def test_folder_and_symbol_may_start_with_a_dash(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "-odd").mkdir()
            (Path(directory) / "-odd/app.txt").write_text("run --dry-run\n")
            result = subprocess.run(["/bin/bash", str(SCRIPT_DIR / "find-usages.sh"), "--dry-run", "-odd"],
                                    cwd=directory, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("-odd/app.txt:1:run --dry-run", result.stdout)

    def test_naming_variants_are_complete_and_not_repeated(self):
        expected = {
            "user_id": ["userId", "UserId", "user-id", "USER_ID"],
            "User": ["user"],
            "HTTPServer": ["http_server", "httpServer", "HttpServer", "http-server", "HTTP_SERVER"],
            "_privateField": ["_private_field", "_PrivateField", "_private-field", "_PRIVATE_FIELD"],
        }
        with tempfile.TemporaryDirectory() as directory:
            for symbol, variants in expected.items():
                with self.subTest(symbol=symbol):
                    lines = self.run_helper(symbol, directory).stdout.splitlines()
                    found = [line[len("=== Naming variant: "):-len(" ===")] for line in lines if line.startswith("=== Naming variant")]
                    self.assertEqual(found, variants)

    def test_invalid_utf8_and_huge_lines_do_not_break_the_report(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as tools:
            (Path(directory) / "tests").mkdir()
            (Path(directory) / "tests/latin.txt").write_bytes(b"caf\xe9 marker_symbol\n")
            (Path(directory) / "bundle.js").write_text("x" * 200_000 + " marker_symbol\n")
            results = {"grep": self.run_with_grep(directory, "marker_symbol", tools)}
            if shutil.which("rg"):
                results["rg"] = subprocess.run(["/bin/bash", str(SCRIPT_DIR / "find-usages.sh"), "marker_symbol", directory],
                                               capture_output=True, env={**os.environ, "LC_ALL": "en_US.UTF-8"})
            for backend, result in results.items():
                with self.subTest(backend=backend):
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(b"latin.txt", result.stdout.split(b"=== Tests mentioning")[1])
                    self.assertIn(b"bundle.js:1:", result.stdout)
                    self.assertLess(len(result.stdout), 5_000)

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "Needs a user that file permissions restrict")
    def test_unreadable_file_keeps_results_but_is_not_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "app.txt").write_text("marker_symbol\nTODO first\n")
            locked = Path(directory) / "locked.txt"
            locked.write_text("marker_symbol\n")
            locked.chmod(0)
            result = self.run_helper("marker_symbol", directory)
            self.assertEqual(result.returncode, 2)
            self.assertIn("app.txt:1:marker_symbol", result.stdout)
            self.assertIn("INCOMPLETE", result.stderr)
            self.assertNotIn("(none)", result.stdout)
            if shutil.which("timeout") or shutil.which("gtimeout"):
                scan = subprocess.run(["/bin/bash", str(SCRIPT_DIR / "scan-risky-patterns.sh"), directory], capture_output=True, text=True)
                self.assertEqual(scan.returncode, 2)
                self.assertIn("app.txt:2:TODO first", scan.stdout)
                self.assertIn("Disabled safeguards", scan.stdout)

    def test_grouping_uses_file_paths_inside_the_searched_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "tests-checkout"
            (root / "tests").mkdir(parents=True)
            (root / "app.py").write_text("marker_symbol = 'latest'\n")
            (root / "tests/check.py").write_text("marker_symbol\n")
            result = self.run_helper("marker_symbol", root)
            self.assertEqual(result.returncode, 0, result.stderr)
            section = result.stdout.split("=== Tests mentioning the symbol ===")[1].split("===")[0]
            self.assertIn("tests/check.py", section)
            self.assertNotIn("app.py", section)


@unittest.skipUnless(Path("/bin/bash").exists() and shutil.which("git"), "Optional Bash/Git helpers")
class CoChangeTests(unittest.TestCase):
    def git(self, root, *arguments):
        return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                               *arguments], cwd=root, capture_output=True, text=True, check=True,
                              env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})

    def run_helper(self, root, filename, limit="200"):
        return subprocess.run(["/bin/bash", str(SCRIPT_DIR / "co-change.sh"), filename, limit],
                              cwd=root, capture_output=True, text=True)

    def fixture(self, root, peer=True):
        self.git(root, "init", "--quiet")
        (Path(root) / "target.txt").write_text("fixture\n")
        if peer:
            (Path(root) / "peer with spaces.txt").write_text("fixture\n")
        self.git(root, "add", ".")
        self.git(root, "commit", "--quiet", "-m", "fixture")

    def test_single_commit_is_not_dropped_at_eof(self):
        with tempfile.TemporaryDirectory() as directory:
            self.fixture(directory)
            result = self.run_helper(directory, "target.txt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("peer with spaces.txt", result.stdout)

    def test_no_cochanges_is_valid_empty_result(self):
        with tempfile.TemporaryDirectory() as directory:
            self.fixture(directory, peer=False)
            result = self.run_helper(directory, "target.txt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("(none)", result.stdout)

    def test_bad_limit_is_not_reported_as_empty_history(self):
        with tempfile.TemporaryDirectory() as directory:
            self.fixture(directory)
            result = self.run_helper(directory, "target.txt", "invalid")
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("(none)", result.stdout)

    def test_target_is_not_its_own_peer_when_run_from_a_subdirectory(self):
        with tempfile.TemporaryDirectory() as directory:
            self.git(directory, "init", "--quiet")
            nested = Path(directory) / "nested"
            nested.mkdir()
            (nested / "target.txt").write_text("fixture\n")
            (nested / "peer.txt").write_text("fixture\n")
            self.git(directory, "add", ".")
            self.git(directory, "commit", "--quiet", "-m", "fixture")
            for name in ("target.txt", "./target.txt"):
                with self.subTest(name=name):
                    result = self.run_helper(nested, name)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("nested/peer.txt", result.stdout)
                    self.assertNotIn("nested/target.txt", result.stdout)

    def commit(self, root, message, author="Fixture", **files):
        for name, text in files.items():
            path = Path(root) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git(root, "add", "-A")
        self.git(root, "commit", "--quiet", "--author", f"{author} <a@example.invalid>", "-m", message)

    def test_brackets_in_a_path_are_literal(self):
        with tempfile.TemporaryDirectory() as directory:
            self.git(directory, "init", "--quiet")
            self.commit(directory, "one", **{"app/[id]/page.tsx": "1", "peer.ts": "1"})
            self.commit(directory, "other route", **{"app/i/page.tsx": "1", "unrelated.ts": "1"})
            result = self.run_helper(directory, "app/[id]/page.tsx")
            self.assertIn("1 peer.ts", result.stdout)
            self.assertNotIn("unrelated.ts", result.stdout)
            history = subprocess.run(["/bin/bash", str(SCRIPT_DIR / "file-history.sh"), "app/[id]/page.tsx"],
                                     cwd=directory, capture_output=True, text=True)
            self.assertNotIn("other route", history.stdout)

    def test_rename_keeps_authors_and_is_not_a_peer(self):
        with tempfile.TemporaryDirectory() as directory:
            self.git(directory, "init", "--quiet")
            text = "line\n" * 30
            self.commit(directory, "one", "Ana", **{"old name.js": text, "peer.js": "1"})
            self.git(directory, "mv", "old name.js", "new name.js")
            self.commit(directory, "move", "Budi")
            result = self.run_helper(directory, "new name.js")
            self.assertIn("1 peer.js", result.stdout)
            self.assertNotIn("old name.js", result.stdout)
            history = subprocess.run(["/bin/bash", str(SCRIPT_DIR / "file-history.sh"), "new name.js"],
                                     cwd=directory, capture_output=True, text=True)
            self.assertIn("1 Ana", history.stdout)
            self.assertIn("1 Budi", history.stdout)
            self.assertIn("git blame -w -C -C -C new\\ name.js", history.stdout)

    def test_shallow_clone_is_not_read_as_coupling(self):
        with tempfile.TemporaryDirectory() as directory:
            source, clone = Path(directory) / "source", Path(directory) / "clone"
            source.mkdir()
            self.git(source, "init", "--quiet")
            self.commit(source, "one", **{"target.txt": "1"})
            self.commit(source, "two", **{"unrelated.txt": "1"})
            self.git(directory, "clone", "--quiet", "--depth", "1", source.as_uri(), str(clone))
            result = self.run_helper(clone, "target.txt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("shallow clone", result.stdout)
            self.assertNotIn("unrelated.txt", result.stdout)

    def test_history_rejects_an_invalid_count(self):
        with tempfile.TemporaryDirectory() as directory:
            self.fixture(directory)
            for count in ("abc", "0", "-3"):
                result = subprocess.run(["/bin/bash", str(SCRIPT_DIR / "file-history.sh"), "target.txt", count],
                                        cwd=directory, capture_output=True, text=True)
                self.assertEqual((result.returncode, result.stdout), (2, ""), count)

    def test_path_without_history_is_failure_not_an_empty_result(self):
        with tempfile.TemporaryDirectory() as directory:
            self.fixture(directory)
            for script in ("co-change.sh", "file-history.sh"):
                with self.subTest(script=script):
                    result = subprocess.run(["/bin/bash", str(SCRIPT_DIR / script), "mistyped.txt"],
                                            cwd=directory, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn("(none)", result.stdout)
                    self.assertIn("No commits", result.stderr)

    def test_long_history_does_not_abort_before_contributors(self):
        with tempfile.TemporaryDirectory() as directory:
            self.fixture(directory)
            message = "x" * 4000
            for number in range(60):
                (Path(directory) / "target.txt").write_text(f"{number}\n")
                self.git(directory, "commit", "--quiet", "-am", message)
            result = subprocess.run(["/bin/bash", str(SCRIPT_DIR / "file-history.sh"), "target.txt", "60"],
                                    cwd=directory, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Fixture", result.stdout.split("=== Contributors")[1])


if __name__ == "__main__":
    unittest.main()
