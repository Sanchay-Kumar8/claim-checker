import json
from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase
from unittest.mock import call, patch

from claim_checker.__main__ import EXAMPLES, main
from claim_checker.checker import check_answer
from claim_checker.inference import Scores


def simulate(reference, answer):
    return check_answer(reference, answer, scorer=lambda evidence, claim:
                        [Scores(1, 0, 0)] * len(evidence))


class InteractiveTests(TestCase):
    def session(self, lines, scorer=simulate):
        output = StringIO()
        with patch("sys.argv", ["checker"]), redirect_stdout(output), \
                patch("rich.console.Console.input", side_effect=lines), \
                patch("claim_checker.interactive.check_answer", side_effect=scorer) as check:
            main()
        return output.getvalue(), check

    def test_validation_multiline_and_reuse(self):
        output, check = self.session([
            "9", "1", " ", "END", "One.", "", "Two.", "END",
            "END", "[bold]One.[/bold]", "END", "1", "Two.", "END", "4",
        ])
        self.assertEqual(check.call_args_list, [
            call("One.\n\nTwo.", "[bold]One.[/bold]"), call("One.\n\nTwo.", "Two."),
        ])
        self.assertEqual(output.count("cannot be empty"), 2)
        self.assertIn("[bold]One.[/bold]", output)
        self.assertIn("Support rate: 100.00%", output)
        self.assertIn('Evidence: "One."', output)

    def test_all_examples(self):
        for index, path in enumerate(sorted(EXAMPLES.glob("*.json")), 1):
            case = json.loads(path.read_text(encoding="utf-8"))
            _, check = self.session(["2", str(index), "4"])
            check.assert_called_once_with(case["reference"], case["answer"])

    def test_conflicting_quotes(self):
        def conflict(ref, answer):
            return check_answer(ref, answer, scorer=lambda e, c:
                                [Scores(1, 0, 0), Scores(0, 1, 0)])

        output, _ = self.session(["1", "Cats allowed. Cats banned.", "END",
                                  "Cats allowed.", "END", "4"], conflict)
        for text in ("UNSUPPORTED", "Conflicting evidence", '"Cats allowed."', '"Cats banned."'):
            self.assertIn(text, output)

    def test_error_returns_to_menu(self):
        output, _ = self.session(["1", "A", "END", "B", "END", "3"], ValueError("Too long"))
        self.assertIn("Check failed: Too long", output)
        self.assertIn("Goodbye.", output)

    def test_interrupt_and_eof(self):
        for error in (KeyboardInterrupt, EOFError):
            output, check = self.session(["1", error])
            check.assert_not_called()
            self.assertIn("Goodbye.", output)
