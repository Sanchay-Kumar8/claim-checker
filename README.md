# Claim checker

Check an AI answer against a short policy. Each claim gets a verdict and, when available, a quoted policy sentence.

## Run

With Git and [uv](https://docs.astral.sh/uv/) installed, open a terminal and run

```sh
git clone https://github.com/Sanchay-Kumar8/claim-checker.git
cd claim-checker
uv run python -m claim_checker
```

Choose **1** to paste a reference, then an answer. Finish each input with
`END` in uppercase on its own line. Blank lines are allowed. Choose **2**
at the initial menu to try a built-in example instead.

After a report, choose **1** to check another answer against the same reference
(including an example's reference). Choose **Exit** or press Ctrl+C to quit.
The terminal displays verdicts, evidence and the percentage of claims supported.

### One-shot JSON output

From the repository root, run the mixed example.

```sh
uv run python -m claim_checker --example mixed
```

The first run downloads Python dependencies and [DeBERTa NLI](https://huggingface.co/cross-encoder/nli-deberta-v3-small). Inference runs on the CPU. No API key is required. Use Python 3.11–3.13. Other examples are `supported`, `unsupported`, `contradicted` and `off_topic`.

For your own UTF-8 text files, run

```sh
uv run python -m claim_checker --reference policy.txt --answer answer.txt
```

Or import the function from the project root.

```python
from claim_checker import check_answer

report = check_answer("Digital products are non-refundable.",
                      "Digital products are eligible for refunds.")
print(report["claims"])
```

## Reading the report

In the mixed case, the policy allows unused products to be returned within 30 days and requires a receipt. The expected verdicts are:

| Claim | Expected verdict |
| --- | --- |
| Unused products can be returned within 30 days. | SUPPORTED |
| You must provide a receipt. | SUPPORTED |
| Return shipping is free. | UNSUPPORTED |

The policy says nothing about shipping fees. Calling the last claim false would go beyond the evidence.

The splitter handles sentences, lists, semicolons and a few independent clauses. For each claim the model scores every policy sentence as a premise with the claim as the hypothesis. This costs one comparison per sentence per claim. Pairs over the model limit raise an error.

Before ranking contradictions, the checker requires a sentence to share at least half of the distinct content words in the claim. It ignores numbers and common grammatical words for this overlap check. The model still sees the original text. This prevents a receipt requirement from contradicting a shipping claim. Paraphrased contradictions with little word overlap may be missed. Entailment has no overlap restriction.

The strongest entailment or contradiction at or above 0.80 determines the verdict and evidence. If both qualify, the checker returns UNSUPPORTED with a conflict warning and both quotes. If neither qualifies, it returns UNSUPPORTED without a quote. The threshold is a heuristic. Scores are uncalibrated. The support rate counts supported claims divided by all claims.

## Check the work

```sh
uv run pytest -v
```

The model test compares actual predictions with the five human-written fixtures in `examples/`. The CLI reads only their reference and answer. Expected labels are used only in tests. To run just the offline tests with standard Python, use:

```sh
python -m unittest discover -s tests -k test_splitter
python -m unittest discover -s tests -k test_cli -k test_empty -k test_weak -k test_evidence -k test_unrelated -k test_relevant
```

The initial model run flagged unrelated policy sentences as contradictions in three examples. The offline regression tests simulate those predictions to check the relevance filter. After adding the filter, all nine tests passed on Windows with Python 3.11.9, including all five real-model example cases. These examples helped shape the filter, so the results do not measure accuracy on unseen policies.

## Limitations and next change

"Customers may return books and receive free shipping" stays one claim. A partially supported sentence can therefore hide an invented benefit. Numerical changes, abbreviations and pronouns can also cause mistakes. This checks stated claims only. Detecting omissions would require knowing which facts the customer needed.

I would test adjacent evidence windows on policies such as "Returns are accepted. This excludes clearance items." Scoring each sentence alone can miss which rule the exception modifies. I would measure false approvals on labelled exception cases before changing the default.
