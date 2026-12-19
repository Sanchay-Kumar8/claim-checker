from unittest import TestCase
from claim_checker.splitter import split_text


class SplitTests(TestCase):
    def test_lists_and_decimals(self):
        text = "1. Fee is $2.50. Tax applies.\n- Free pickup; no exchanges."
        self.assertEqual(split_text(text), [
            "Fee is $2.50.", "Tax applies.", "Free pickup", "no exchanges."
        ])

    def test_independent_clauses(self):
        text = "We accept books and toys but shipping is extra."
        self.assertEqual(split_text(text, claims=True),
                         ["We accept books and toys", "shipping is extra."])
        self.assertEqual(split_text(text), [text])
