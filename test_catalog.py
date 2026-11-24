import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("catalog.py")


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "data.json"

    def invoke(self, *args, terminal=""):
        return subprocess.run([sys.executable, str(SCRIPT), "--data", str(self.path), *args],
                              input=terminal, text=True, capture_output=True)

    def test_interactive_create_then_reopen_with_direct_arguments(self):
        result = self.invoke(terminal="create\n  Орест \nКартограф\nportraits/o.svg\nrefresh\nshow\n2\nexit\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Портрет: portraits/o.svg", result.stdout)
        fresh = self.invoke("show", "2")
        self.assertIn("2. Орест (Картограф)", fresh.stdout)
        self.assertIn("Портрет: portraits/o.svg", fresh.stdout)
        self.assertEqual(len(json.loads(self.path.read_text(encoding="utf-8"))), 2)

    def test_invalid_fields_and_unknown_id(self):
        result = self.invoke("create", "--name", " ", "--role", "Дослідник")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(self.path.exists())
        self.assertIn("не знайдено", self.invoke("show", "999").stderr)

    def test_named_create_without_portrait(self):
        self.assertEqual(self.invoke("create", "--name", "Іва", "--role", "Майстриня").returncode, 0)
        self.assertIn("Портрет: не зазначено", self.invoke("show", "2").stdout)
