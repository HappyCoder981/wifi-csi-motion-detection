import unittest
from analysis import Event, calibrate, counts, events, read_runs, score_seconds


class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = read_runs()
        cls.a = score_seconds(cls.runs["A"])
        cls.b = score_seconds(cls.runs["B"])

    def test_export(self):
        self.assertEqual(set(self.runs), {"A", "B"})
        for key, frames, pairs in [("A", 476, 455), ("B", 487, 464)]:
            rows = self.runs[key]
            self.assertEqual(len(rows), frames)
            self.assertEqual(sum(x is not None for _, x in rows), pairs)
            self.assertNotIn(None, score_seconds(rows))

    def test_calibration(self):
        self.assertEqual(calibrate(self.a)[2], 11.3479)
        self.assertEqual(calibrate(self.b)[2], 1.5004)
        with self.assertRaises(ValueError):
            calibrate([None] * 25)
        with self.assertRaises(ValueError):
            calibrate([1.0] * 25)

    def test_complete_cues(self):
        self.assertEqual(counts(self.a, 11.3479), ((22, 30), (8, 30)))
        self.assertEqual(counts(self.b, 1.5004), ((28, 30), (21, 30)))
        self.assertEqual(counts(self.b, 11.3479), ((26, 30), (4, 30)))

    def test_original_console_windows(self):
        self.assertEqual(counts(self.a, 11.3479, 2), ((19, 24), (3, 24)))
        self.assertEqual(counts(self.b, 1.5004, 2), ((24, 24), (15, 24)))
        self.assertEqual(counts(self.b, 11.3479, 2), ((24, 24), (0, 24)))

    def test_recorded_alerts(self):
        self.assertEqual(list(events(self.b, 1.5004)),
                         [Event(27, 30, 59), Event(65, 68, 79)])
        self.assertEqual(list(events(self.b, 11.3479)),
                         [Event(27, 30, 36), Event(46, 49, 57), Event(66, 69, 76)])

    def test_missing_score_and_equality_reset_streak(self):
        scores = [None] * 25 + [2, 2, None, 2, 2, 1, 2, 2, 2]
        self.assertEqual(list(events(scores, 1)), [Event(31, 34, 34)])

    def test_sparse_bins(self):
        self.assertIsNone(score_seconds([(0.2, 1), (0.5, 3)])[0])
        self.assertIsNone(score_seconds([(0.1, None), (0.2, None), (0.5, 3)])[0])


if __name__ == "__main__":
    unittest.main()
