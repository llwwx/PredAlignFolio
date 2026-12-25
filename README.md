# PredAlignFolio

**Require one-to-one prediction/ground-truth joins before scoring accuracy.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Read ground-truth and per-model prediction CSV files, index by stable ID (not row order), enforce full expected coverage and label taxonomy. Return paired accuracy only for complete valid models; expose sample IDs for missing/extra predictions and invalid labels.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
predalignfolio examples/clean.json
predalignfolio examples/flagged.json --json
```

Or run without installing: `python predalignfolio.py examples/clean.json`.

## Input contract

truth_csv, models [{id,csv}], labels unique nonempty strings. CSV UTF-8 exactly id,label header; paths relative to JSON directory. Duplicate IDs are invalid input. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from predalignfolio import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
truth_samples: 3
models: 1
flagged_models: 0
exit: 0
```
### Flagged fixture

```text
truth_samples: 3
models: 1
flagged_models: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Closed-set single-label accuracy, no weighting or multilabel. Ground truth provenance and taxonomy validity supplied by caller; does not select thresholds or tune.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
