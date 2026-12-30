"""Require one-to-one prediction/ground-truth joins before scoring accuracy."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "PredAlignFolio"
TAGLINE = "Require one-to-one prediction/ground-truth joins before scoring accuracy."


def _recall_audit(truth, predictions, floors):
    """Count each directed error once, leaving unsupported labels undefined."""
    from collections import Counter

    totals = Counter(truth.values())
    cells = Counter((actual, predictions[key]) for key, actual in truth.items())
    per_label = []
    failed = []
    for label, floor in sorted(floors.items()):
        support = totals[label]
        hits = cells[label, label]
        recall = hits / support if support else None
        if recall is None or recall < floor:
            failed.append(label)
        per_label.append(
            {
                "label": label,
                "support": support,
                "correct": hits,
                "recall": recall,
                "minimum": floor,
            }
        )
    errors = [
        {"truth": a, "predicted": b, "count": v} for (a, b), v in sorted(cells.items()) if a != b
    ]
    return {"labels": per_label, "failed_labels": failed, "confusions": errors}


def analyze(data, base_dir):
    import csv

    labs = data["labels"]
    if (
        not isinstance(labs, list)
        or not labs
        or any(not isinstance(x, str) or not x for x in labs)
        or len(set(labs)) != len(labs)
    ):
        raise ValueError("invalid labels")
    floors = data.get("min_recall", {})
    if "min_recall" in data:
        if not isinstance(floors, dict) or not floors or floors.keys() - set(labs):
            raise ValueError("min_recall requires one or more known labels")
        floors = {k: num(v) for k, v in floors.items()}
        if any(not 0 <= v <= 1 for v in floors.values()):
            raise ValueError("min_recall values must be in [0, 1]")
    base = base_dir.resolve()

    def load(p):
        try:
            return _read_csv(p)
        except csv.Error as exc:
            raise ValueError(f"malformed CSV in {p}: {exc}") from exc

    def _read_csv(p):
        if (
            not isinstance(p, str)
            or not p
            or any(x in p for x in ("\\", ":"))
            or any(x in ("", ".", "..") for x in p.split("/"))
        ):
            raise ValueError("unsafe path")
        path = (base / p).resolve()
        if not path.is_relative_to(base) or path.stat().st_size > 20_000_000:
            raise ValueError("unsafe/large CSV")
        out = {}
        with path.open(encoding="utf-8-sig", newline="") as f:
            rr = csv.DictReader(f, strict=True)
            if (
                rr.fieldnames is None
                or set(rr.fieldnames) != {"id", "label"}
                or len(rr.fieldnames) != 2
            ):
                raise ValueError("invalid CSV header")
            for r in rr:
                if None in r or any(v is None for v in r.values()) or not r["id"] or r["id"] in out:
                    raise ValueError("duplicate/invalid row")
                out[r["id"]] = r["label"]
        return out

    truth = load(data["truth_csv"])
    if not truth or any(v not in labs for v in truth.values()):
        raise ValueError("invalid truth")
    seen = set()
    out = []
    bad = 0
    recall_failures = 0
    for m in rows(data, "models"):
        k = m["id"]
        if not isinstance(k, str) or not k or k in seen:
            raise ValueError("invalid model ID")
        seen.add(k)
        p = load(m["csv"])
        missing = sorted(truth.keys() - p.keys())
        extra = sorted(p.keys() - truth.keys())
        invalid = sorted(i for i, v in p.items() if v not in labs)
        ok = not (missing or extra or invalid)
        bad += not ok
        correct = sum(p[i] == truth[i] for i in truth) if ok else None
        out.append(
            {
                "id": k,
                "missing": missing,
                "extra": extra,
                "invalid_label": invalid,
                "accuracy": correct / len(truth) if ok else None,
                "correct": correct,
            }
        )
        if floors:
            audit = _recall_audit(truth, p, floors) if ok else None
            out[-1]["recall_audit"] = audit
            if audit and audit["failed_labels"]:
                recall_failures += 1
                bad += 1
    if not out:
        raise ValueError("need models")
    summary = {"truth_samples": len(truth), "models": len(out), "flagged_models": bad}
    if floors:
        summary["recall_failures"] = recall_failures
    return report(not bad, summary, {"models": out})


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
