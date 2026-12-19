import argparse
import json
from pathlib import Path

from .checker import check_answer

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def main():
    parser = argparse.ArgumentParser(description="Run without arguments for interactive mode.")
    parser.add_argument("--example", choices=sorted(p.stem for p in EXAMPLES.glob("*.json")))
    parser.add_argument("--reference", type=Path, help="UTF-8 policy file")
    parser.add_argument("--answer", type=Path, help="UTF-8 answer file")
    args = parser.parse_args()
    if not any(vars(args).values()):
        from .interactive import run

        return run(EXAMPLES)
    try:
        if args.example and not (args.reference or args.answer):
            case = json.loads((EXAMPLES / f"{args.example}.json").read_text(encoding="utf-8"))
            reference, answer = case["reference"], case["answer"]
        elif args.reference and args.answer and not args.example:
            reference = args.reference.read_text(encoding="utf-8-sig")
            answer = args.answer.read_text(encoding="utf-8-sig")
        else:
            parser.error("Choose --example or supply both --reference and --answer.")
        print(json.dumps(check_answer(reference, answer), indent=2))
    except (OSError, ValueError, ImportError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
