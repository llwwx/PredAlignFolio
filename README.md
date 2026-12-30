<div align="center">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PredAlignFolio/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="PredAlignFolio · Matching IDs can still hide a miss" width="100%">

**Align prediction and truth CSVs by ID, then inspect class recall and the exact labels behind a failed target.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## One-minute demo

The [prediction](examples/pred.csv) gets two of three IDs right. Of the two [true A rows](examples/truth.csv), one became B. Class A misses a 75% recall target even though all IDs match.

From the checkout with Python 3.11 or later

```bash
python predalignfolio.py examples/recall.json --json
```

[Input](examples/recall.json) → [Full report](examples/recall.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="One of two A samples was predicted as B. Recall for A is 50%, below its 75% minimum." width="100%">

> Review the A → B error before changing the threshold. All three IDs are present, so the shortfall is in classification.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"truth_csv":"truth.csv","models":[{"id":"model","csv":"pred.csv"}],"labels":["A","B"],"min_recall":{"A":0.75,"B":1}}
```

Reported `summary`

```json
{"truth_samples":3,"models":1,"flagged_models":1,"recall_failures":1}
```

</details>

## Reading the confusion counts

Map label names to thresholds in `min_recall`. Each value must be in [0, 1]. In `details.models[0].recall_audit`, `labels` gives the support, correct count and recall for each monitored class. Equality passes. A required class with zero support has null recall and needs review even at a zero floor. `confusions` groups actual → predicted errors across all classes.

If a model has missing IDs, extra IDs or unknown labels, both its accuracy and its recall audit are null. Other models are checked independently. Omit `min_recall` for the original alignment check.

## Why PredAlignFolio?

- Rows are shuffled between exports.
- A prediction is missing.
- A class falls outside the vocabulary.

## How it works

Read ground-truth and per-model prediction CSV files, index by stable ID (not row order), enforce full expected coverage and label taxonomy. Return paired accuracy only for complete valid models; expose sample IDs for missing/extra predictions and invalid labels.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python predalignfolio.py examples/clean.json
python -m pip install .
predalignfolio examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
predalignfolio examples/flagged.json
```

<img src="assets/demo.svg" alt="PredAlignFolio terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from predalignfolio import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["models"][0]["csv"] = "bad.csv"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "truth_samples": 3,
  "models": 1,
  "flagged_models": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
predalignfolio examples/clean.json --json > report.json
```

## Input and output

truth_csv, models [{id,csv}], labels unique nonempty strings. CSV UTF-8 exactly id,label header; paths relative to JSON directory. Duplicate IDs are invalid input.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `truth_csv` | `truth.csv` | `truth.csv` |
| `models` | array (1) | array (1) |
| `labels` | array (2) | array (2) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `truth_samples` | `3` | `3` |
| `models` | `1` | `1` |
| `flagged_models` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
predalignfolio [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Closed-set, single-label accuracy and per-label recall use unweighted examples. Ground truth provenance and taxonomy validity supplied by caller; does not select thresholds or tune.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
