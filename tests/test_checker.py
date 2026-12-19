import json
from importlib.util import find_spec
from unittest import TestCase, skipUnless
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from claim_checker import check_answer
from claim_checker.__main__ import EXAMPLES, main
from claim_checker.inference import Scores, load_model

YES = Scores(.9, .05, .05)
NO = Scores(.05, .9, .05)
UNKNOWN = Scores(.05, .05, .9)


class CheckerTests(TestCase):
    def test_empty_input(self):
        for pair in [("", "Answer"), ("Policy", "  ")]:
            with self.assertRaises(ValueError):
                check_answer(*pair)

    def test_weak_and_conflicting_evidence(self):
        for predictions in [[YES, NO], [UNKNOWN, Scores(.79, .1, .11)]]:
            row = check_answer("Returns allowed. Returns prohibited.", "Returns allowed.",
                               scorer=lambda *_: predictions)["claims"][0]
            self.assertEqual(row["verdict"], "UNSUPPORTED")
            self.assertIsNone(row["evidence"])
            self.assertEqual("warning" in row, predictions == [YES, NO])

    def test_unrelated_contradictions(self):
        for name in ("mixed", "off_topic", "supported"):
            case = json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))
            # Stress the negative filter with strong contradictions on all
            # unrelated pairs, even the sentence sharing the word "return".
            predictions = {
                "mixed": [[YES, NO], [NO, YES], [NO, NO]],
                "off_topic": [[NO]],
                "supported": [[YES, NO], [NO, YES]],
            }
            batches = iter(predictions[name])
            report = check_answer(case["reference"], case["answer"],
                                  scorer=lambda *_: next(batches))
            self.assertEqual([r["verdict"] for r in report["claims"]], case["expected"])

    def test_relevant_contradiction_can_rank_second(self):
        result = check_answer("Pickup is free. Digital products are non-refundable.",
                              "Digital products are eligible for refunds.",
                              scorer=lambda *_: [Scores(.001, .998, .001), NO])
        self.assertEqual(result["claims"][0]["verdict"], "CONTRADICTED")
        self.assertEqual(result["claims"][0]["evidence"], "Digital products are non-refundable.")

    def test_evidence_and_summary(self):
        batches = iter([[UNKNOWN, YES], [NO, UNKNOWN], [UNKNOWN, UNKNOWN]])
        result = check_answer("No refunds. Free pickup.", "Pickup is free. Refunds allowed. Free gifts.",
                              scorer=lambda *_: next(batches))
        self.assertEqual([r["evidence"] for r in result["claims"]],
                         ["Free pickup.", "No refunds.", None])
        self.assertEqual(result["summary"], dict(supported=1, contradicted=1,
                         unsupported=1, total_claims=3, support_rate=.3333))

    def test_cli_all_examples_with_simulated_predictions(self):
        for path in EXAMPLES.glob("*.json"):
            output = StringIO()
            with patch("sys.argv", ["checker", "--example", path.stem]), redirect_stdout(output), \
                    patch("claim_checker.__main__.check_answer", side_effect=lambda r, a:
                          check_answer(r, a, scorer=lambda e, c: [UNKNOWN] * len(e))):
                main()
            result = json.loads(output.getvalue())
            case = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(len(result["claims"]), len(case["expected"]))

    @skipUnless(find_spec("torch") and find_spec("transformers"), "Install model dependencies with uv")
    def test_model_examples(self):
        load_model()  # Report a shared initialization failure only once.
        paths = sorted(EXAMPLES.glob("*.json"))
        self.assertEqual(len(paths), 5)
        for path in paths:
            with self.subTest(case=path.stem):
                case = json.loads(path.read_text(encoding="utf-8"))
                report = check_answer(case["reference"], case["answer"])
                self.assertEqual([row["verdict"] for row in report["claims"]],
                                 case["expected"], report)
