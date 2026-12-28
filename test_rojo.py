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
