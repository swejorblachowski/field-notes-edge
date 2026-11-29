import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "edge"))
from tripwire import Monitor


class MonitorTests(unittest.TestCase):
    def test_confirmation_expiration_and_rearming(self):
        rules = [{"label": "Code request", "weight": 3, "phrases": ["read me the code"]}]
        monitor = Monitor(rules)
        self.assertEqual(monitor.check(0, "read me the code"), [])
        self.assertEqual(monitor.check(1, ""), [])
        self.assertEqual(monitor.check(2, "read me the code", final=True), [])
        self.assertEqual(monitor.check(3, ""), ["Code request"])
        self.assertEqual(monitor.check(4, ""), [])
        self.assertEqual(monitor.check(37, ""), [])
        self.assertFalse(monitor.active)
        self.assertEqual(len(monitor.lines), 0)
        self.assertEqual(monitor.check(38, "read me the code"), [])
        self.assertEqual(monitor.check(39, "read me the code"), ["Code request"])
