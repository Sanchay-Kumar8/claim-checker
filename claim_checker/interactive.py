"""Terminal session for checking answers without command-line flags."""
import json

from rich.console import Console

from .checker import check_answer
from .display import show_report


def choose(console, options):
    for number, option in enumerate(options, 1):
        console.print(f"  {number}. {option}")
    while True:
        choice = console.input("Choice: ").strip()
        if choice in map(str, range(1, len(options) + 1)):
            return options[int(choice) - 1]
        console.print(f"Enter a number from 1 to {len(options)}.", style="yellow")


def read_text(console, label):
    console.print(f"Enter the {label}. Type END on its own line to finish.", style="bold")
    lines = []
    while True:
        line = console.input("> ")
        if line != "END":
            lines.append(line)
        elif any(part.strip() for part in lines):
            return "\n".join(lines)
        else:
            console.print(f"The {label} cannot be empty. Try again.", style="yellow")
            lines.clear()


def run(examples):
    console = Console(markup=False, highlight=False, emoji=False)
    console.rule("Claim Checker")
    reuse = "Check another answer against the same reference"
    new = "Enter a new reference and answer"
    sample = "Try an example"
    reference = None
    try:
        while True:
            options = [new, sample, "Exit"]
            if reference is not None:
                options.insert(0, reuse)
            action = choose(console, options)
            if action == "Exit":
                break
            try:
                if action == sample:
                    paths = {p.stem: p for p in sorted(examples.glob("*.json"))}
                    name = choose(console, [*paths, "Back"])
                    if name == "Back":
                        continue
                    case = json.loads(paths[name].read_text(encoding="utf-8"))
                    ref, answer = case["reference"], case["answer"]
                    console.print("Reference:", ref)
                    console.print("Answer:", answer)
                else:
                    ref = reference if action == reuse else read_text(console, "reference")
                    answer = read_text(console, "answer")
                with console.status("Checking claims..."):
                    report = check_answer(ref, answer)
            except (OSError, ValueError, ImportError, RuntimeError, KeyError) as exc:
                console.print(f"Check failed: {exc}", style="red")
                continue
            reference = ref
            show_report(console, report)
    except (KeyboardInterrupt, EOFError):
        console.print()
    console.print("Goodbye.")
