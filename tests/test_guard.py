import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from token_guard import TokenGuard

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "examples/shipping.json"


class Routing(unittest.TestCase):
    def setUp(self):
        self.guard = TokenGuard(**json.loads(POLICY.read_text(encoding="utf-8")))

    def test_exact_and_normalized(self):
        for message in (" KARGOM   NEREDE! ", "Ｗhere is my order?", "SİPARİŞİM NE ZAMAN GELİR?"):
            result = self.guard.check(message)
            self.assertEqual(result.action, "allow")
            self.assertEqual(result.allow_score, 1)
        self.assertEqual(self.guard.check("SİPARİŞİMİ İPTAL ET!").action, "deny")

    def test_unknown_empty_and_limits(self):
        for message in ("", "  ", "?!", "🌧", "What is the weather?"):
            self.assertEqual(self.guard.check(message).action, "review")
        self.assertEqual(self.guard.check("a" * 4097).reason, "too_long")
        with self.assertRaises(TypeError):
            self.guard.check(None)

    def test_mixed_intent(self):
        for msg in ("Kargom nerede ve adresimi değiştir", "Cancel my order and where is my order",
                    "What time is it? Where is my order? Cancel my order"):
            self.assertEqual(self.guard.check(msg).action, "deny")
        self.assertEqual(self.guard.check("Kargom nerede? Bugün hava nasıl?").action, "review")

    def test_ambiguity(self):
        guard = TokenGuard(allowed=["track order one"], not_allowed=["track order two"])
        self.assertEqual(guard.check("track order").reason, "ambiguous")

    def test_invalid_policy(self):
        for examples in ([], ["..."], [" "], ["a"*4097], "a", [12]):
            with self.assertRaises((ValueError, TypeError)):
                TokenGuard(allowed=examples)
        with self.assertRaises(ValueError):
            TokenGuard(allowed=["OK!"], not_allowed=["ok"])
        for bad in (0, -1, 2, True, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                TokenGuard(allowed=["x"], threshold=bad)

    def test_example_snapshot(self):
        examples = ["track order"]
        guard = TokenGuard(allowed=examples)
        examples.clear()
        self.assertEqual(guard.check("track order").action, "allow")


class Command(unittest.TestCase):
    def cli(self, *args, text=""):
        return subprocess.run([sys.executable, "-m", "token_guard", *args],
                              input=text, capture_output=True, encoding="utf-8")

    def test_pipe(self):
        result = self.cli(POLICY, text="Kargom nerede?\nCancel my order\n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([json.loads(line)["action"] for line in result.stdout.splitlines()],
                         ["allow", "deny", "review"])
        self.assertNotIn("Kargom", result.stdout)

    def test_evaluation(self):
        result = self.cli(POLICY, "--evaluate", ROOT / "examples/requests.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([sum(v.values()) for v in json.loads(result.stdout).values()], [4, 4])

    def test_invalid_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad"
            path.write_text("text,expected\nfoo,unknown\n")
            for args in [(path,), (POLICY, "--evaluate", path)]:
                result = self.cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
