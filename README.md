<div align="center">

<img src="assets/banner.svg" alt="PredAlignFolio · Require one-to-one prediction/ground-truth joins before scoring accuracy." width="100%">

**Require one-to-one prediction/ground-truth joins before scoring accuracy.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PredAlignFolio/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## Why PredAlignFolio?

- Rows are shuffled between exports.
- A prediction is missing.
- A class falls outside the vocabulary.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · flagged_models" width="100%">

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

<img src="assets/demo.svg" alt="PredAlignFolio terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Read ground-truth and per-model prediction CSV files, index by stable ID (not row order), enforce full expected coverage and label taxonomy. Return paired accuracy only for complete valid models; expose sample IDs for missing/extra predictions and invalid labels.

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

Closed-set single-label accuracy, no weighting or multilabel. Ground truth provenance and taxonomy validity supplied by caller; does not select thresholds or tune.

## Development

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
