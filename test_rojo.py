import json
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
