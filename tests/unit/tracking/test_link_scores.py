from unittest import TestCase

from experiments.validation.sample import key, sample_ids
from experiments.validation.score import score_links


class LinkScores(TestCase):
    def test_fixed_mismatch(self):
        s = score_links({"a", "b"}, {"b", "c"})
        self.assertEqual([s[k] for k in ("tp", "fp", "fn", "f1", "accuracy")], [1, 1, 1, .5, 0])

    def test_undecidable_and_empty(self):
        s = score_links({"a": None, "b": []}, {"a": ["ignored"], "b": []})
        self.assertEqual((s["undecidable"], s["exact"], s["accuracy"]), (1, 1, 1))
        for k in ("precision", "recall", "f1"):
            self.assertIsNone(s[k])
        self.assertIsNone(score_links({}, {})["accuracy"])

    def test_groups_cannot_cancel(self):
        s = score_links({1: ["a"], 2: []}, {1: [], 2: ["a"]})
        self.assertEqual((s["fp"], s["fn"], s["f1"]), (1, 1, 0))
        with self.assertRaises(ValueError):
            score_links({1: []}, {})

    def test_stable_sampling(self):
        pool = [dict(id=x, stratum="m") for x in "abc"]
        self.assertEqual(sample_ids(pool, 9, {"m": 2}), sample_ids(pool[::-1]+pool, 9, {"m": 2}))
        with self.assertRaises(ValueError):
            key("demo", "abc", "a.py", 1)
