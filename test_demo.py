import unittest
from pathlib import Path

from creative import plan
from evaluate import evaluate
from trade import classify


class DemoTests(unittest.TestCase):
    def test_regression(self):
        self.assertEqual(evaluate(Path(__file__).with_name("cases.csv")), 0)

    def test_invalid_source(self):
        self.assertEqual(classify(dict(company="A", source="https://["), {}), "复核")

    def test_conflict(self):
        self.assertEqual(plan("裙", "裤", [], {})["status"], "确认品类")

    def test_missing(self):
        result = plan("裙", "", ["正面", "侧面"], {"正面": "a.mp4"})
        self.assertEqual(result["missing"], ["侧面"])
        self.assertEqual(result["timeline"], ["a.mp4", None])

    def test_ready(self):
        self.assertEqual(plan("裙", "裙", ["正面"], {"正面":"a"})["status"], "待剪辑")

