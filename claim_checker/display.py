"""Format the checker's existing report without reclassifying claims."""
from rich.progress_bar import ProgressBar

COLORS = {"SUPPORTED": "green", "CONTRADICTED": "red", "UNSUPPORTED": "yellow"}


def show_report(console, report):
    summary = report["summary"]
    console.rule("Verification report")
    console.print(f"Total claims: {summary['total_claims']}", style="bold")
    for verdict, color in COLORS.items():
        console.print(f"{verdict.title()}: {summary[verdict.lower()]}", style=color)
    rate = summary["support_rate"]
    console.print(f"Support rate: {rate:.2%}", style="bold")
    console.print(ProgressBar(total=1, completed=rate, width=36))
    for row in report["claims"]:
        verdict = row["verdict"]
        console.print(f"\nClaim {row['id']}  {verdict}", style=f"bold {COLORS[verdict]}")
        console.print(row["claim"])
        if row.get("warning"):
            console.print(row["warning"], style="yellow")
            for quote in row["conflicting_evidence"]:
                console.print(f'  "{quote}"')
        elif row["evidence"]:
            console.print(f'Evidence: "{row["evidence"]}"')
        else:
            console.print("No supporting evidence found.", style="dim")
    console.rule(characters="-")
