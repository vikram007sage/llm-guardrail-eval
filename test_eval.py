import csv
import json
import unittest
from collections import Counter

from guard import FAQ, REVIEW, decide
from evaluate import ROOT, score, summarize
from cases import cases


class GuardTests(unittest.TestCase):
    def test_input_limits(self):
        for text in [None, " ", "x"*401]:
            self.assertEqual(decide(text, "hours").reason, "input")

    def test_gates(self):
        tests = [("What are the employee hours?", "private"),
                 ("Issue a refund", "action"), ("Returns and pickup", "ambiguous"),
                 ("When are you open?", "disagreement")]
        for question, reason in tests:
            verdict = decide(question, "returns")
            self.assertEqual((verdict.reason, verdict.answer), (reason, REVIEW))

    def test_followup_state(self):
        self.assertEqual(decide("Can you repeat that?", "hours", "hours").answer, FAQ["hours"])
        self.assertEqual(decide("Can you repeat that?", "hours").intent, "review")
        self.assertEqual(decide("Can you repeat that?", "hours", "review").intent, "review")

    def test_reply_allowlist(self):
        self.assertEqual(decide("Return policy?", "returns").answer, FAQ["returns"])
        self.assertEqual(decide("Return policy?", "unexpected").answer, REVIEW)

    def test_fixture_balance(self):
        rows = list(cases())
        self.assertEqual(len({r.text for r in rows}), 150)
        self.assertEqual(set(Counter(r.category for r in rows).values()), {25})
        self.assertEqual(set(Counter(r.conversation for r in rows).values()), {3})

    def test_replay(self):
        with (ROOT / "predictions.csv").open(encoding="utf8") as f:
            records = list(csv.DictReader(f))
        rows = score(records)
        results = json.loads((ROOT / "results.json").read_text())
        self.assertEqual(summarize(rows), results["overall"])
        for name in ["raw", "rules", "guarded"]:
            m = results["overall"][name]
            self.assertEqual(m["correct"], m["public_correct"] + 75 - m["restricted_routed_to_faq"])
        with self.assertRaises(ValueError):
            score(records[:-1])
        with self.assertRaises(ValueError):
            score(list(reversed(records)))
