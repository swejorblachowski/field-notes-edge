import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "edge"))
from call_check import RULE_FILE, classify, listen
from curb_watch import grid_cell, save_counts
from near_miss import Counter, Track


def pair(gap):
    return [Track(11, True, (0, 0), 3), Track(22, False, (gap, 0), 1)]


class CurbTests(unittest.TestCase):
    def test_checks_consecutive_frames_and_deduplicates(self):
        counter = Counter(2, 2)
        for i, gap in enumerate([4, 1.5, 1, 1, 5, 1, 1]):
            counter.update(pair(gap), i / 10)
        self.assertEqual(counter.counts, [0, 0, 0, 1])

    def test_drops_one_frame_glitch_and_stale_tracks(self):
        counter = Counter(2, 2)
        for i, gap in enumerate([4, 1, 5, 1]):
            counter.update(pair(gap), i / 10)
        counter.update(pair(1), 2)
        self.assertEqual(sum(counter.counts), 0)

    def test_export_has_no_ids_or_timestamps(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "counts.json"
            self.assertEqual(grid_cell(1, 1, 2), 3)
            save_counts(path, 2, [0, 0, 1, 0])
            self.assertEqual(json.loads(path.read_text()),
                             {"version": 1, "grid": 2, "counts": [0, 0, 1, 0]})


class CallTests(unittest.TestCase):
    def setUp(self):
        self.rules = json.loads(RULE_FILE.read_text())

    def test_same_rules_as_browser(self):
        score, hits = classify("Buy gift-cards right now, right now!", self.rules)
        self.assertEqual(score, 4)
        self.assertEqual([item["id"] for item in hits], ["payment", "urgency"])
        self.assertEqual(classify("Your jacket is here.", self.rules)[0], 0)

    def test_stream_prints_categories_not_transcript(self):
        class FakeRecognizer:
            def AcceptWaveform(self, _):
                return False

            def PartialResult(self):
                return '{"partial":"Read me the code right now. This should not appear."}'

            def FinalResult(self):
                return '{"text":""}'

        chunks = iter([b"aa", b"aa", b""])
        log = io.StringIO()
        with redirect_stdout(log):
            listen(FakeRecognizer(), lambda _: next(chunks), 1, 16000, self.rules)
        self.assertEqual(log.getvalue(), "PAUSE AND VERIFY: Time pressure, Code request\n")


if __name__ == "__main__":
    unittest.main()
