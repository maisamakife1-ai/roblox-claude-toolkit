import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from check_rojo import audit


class ProjectTests(unittest.TestCase):
    def check(self, path):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "src").mkdir()
            project = root / "demo.project.json"
            node = {"$path": path, "$properties": {"Name": "Demo"}}
            project.write_text(json.dumps({"tree": {"Server": node}}))
            return audit(project)

    def test_existing(self):
        self.assertEqual(self.check("src"), (1, []))

    def test_mapped_node_also_checks_child_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "src").mkdir()
            project = root / "demo.project.json"
            node = {"$path": "src", "Child": {"$path": "src/missing"}}
            project.write_text(json.dumps({"tree": {"Server": node}}))

            self.assertEqual(audit(project), (2, ["tree/Server/Child: missing src/missing"]))
            (root / "src" / "missing").mkdir()
            self.assertEqual(audit(project), (2, []))

    def test_optional(self):
        self.assertEqual(self.check({"optional": "absent"}), (1, []))

    def test_missing(self):
        self.assertEqual(self.check("gone")[1], ["tree/Server: missing gone"])

    def test_parent(self):
        self.assertIn("outside", self.check("../shared")[1][0])

    def test_invalid(self):
        for path in [None, {}, 42, "", "a\x00b"]:
            self.assertIn("invalid", self.check(path)[1][0])

    def test_nonlocal_paths(self):
        for path in ["/etc/example", r"C:\shared", r"\\server\share\file",
                     r"folder\..\other", "src/../src", "C:relative"]:
            with self.subTest(path=path):
                self.assertIn("outside", self.check(path)[1][0])

    def test_single_line_diagnostic(self):
        message = self.check("missing\n\x1b[31m")[1][0]
        self.assertTrue(message.isprintable())
        self.assertIn("missing", message)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires POSIX named pipes")
    def test_project_pipe_returns_input_error_without_waiting_for_writer(self):
        with tempfile.TemporaryDirectory() as folder:
            pipe = Path(folder) / "demo.project.json"
            os.mkfifo(pipe)
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("check_rojo.py")), str(pipe)],
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("regular file", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_size_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "big.json"
            project.write_bytes(b" " * (8 * 1024 * 1024 + 1))
            with self.assertRaisesRegex(ValueError, "8 MiB"):
                audit(project)

    def test_symlink_leaving_project(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "project"
            root.mkdir()
            try:
                (root / "link").symlink_to(root.parent, target_is_directory=True)
            except OSError as exc:
                self.skipTest(str(exc))
            config = root / "example.json"
            config.write_text(json.dumps({"tree": {"$path": "link"}}))
            self.assertIn("outside", audit(config)[1][0])
