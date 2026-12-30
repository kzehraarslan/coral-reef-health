"""Paired validation only; complete hash-matched cohort, no test access."""

import csv
import hashlib
import io
from collections import Counter
from pathlib import Path

import numpy as np

VALIDATION_SHA = "cb5520962fa2ffed67afa1fba471158e3d76e6def3b6289455014d0747c354cc"
CLASSES = ("bleached", "healthy")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_validation(path: Path) -> list[dict]:
    raw = path.read_bytes()
    if sha(raw) != VALIDATION_SHA:
        raise ValueError("Expected the frozen MIXED validation CSV.")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    if (
        len(rows) != 1684
        or len({r["uid"] for r in rows}) != len(rows)
        or Counter(r["domain"] for r in rows) != {"BHD": 194, "NOAA": 1490}
        or any(
            r["split"] != "val" or r["method"] != "MIXED" or r["label"] not in CLASSES
            for r in rows
        )
    ):
        raise ValueError("Invalid validation cohort.")
    return rows


def match_images(root: Path, rows: list[dict]) -> dict[str, Path]:
    """Match content hashes rather than filenames; never substitute or drop rows."""
    missing = {r["uid"] for r in rows}
    found = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {
            ".png",
            ".jpg",
            ".jpeg",
            ".bmp",
            ".webp",
            ".tiff",
            ".tif",
        }:
            continue
        uid = sha(path.read_bytes())
        if uid in missing:
            found[uid] = path
            missing.remove(uid)
        if not missing:
            break
    if missing:
        raise ValueError(
            f"Missing {len(missing)} frozen validation images; no partial accuracy report."
        )
    return found


def paired_metrics(rows: list[dict], candidate: str) -> dict:
    """Compute descriptive sample-level paired metrics, by domain in caller."""
    if not rows or any(
        r["label"] not in CLASSES
        or r["raw"] not in CLASSES
        or r[candidate] not in CLASSES
        for r in rows
    ):
        raise ValueError("Expected labelled paired predictions.")

    def metrics(key):
        recalls, f1 = [], []
        for label in CLASSES:
            tp = sum(r["label"] == label and r[key] == label for r in rows)
            actual = sum(r["label"] == label for r in rows)
            predicted = sum(r[key] == label for r in rows)
            if not actual:
                raise ValueError("Both reference classes required.")
            recalls.append(tp / actual)
            f1.append(2 * tp / (actual + predicted))
        return {
            "accuracy": sum(r["label"] == r[key] for r in rows) / len(rows),
            "balanced_accuracy": float(np.mean(recalls)),
            "macro_f1": float(np.mean(f1)),
            "bleached_recall": recalls[0],
            "healthy_recall": recalls[1],
        }

    before, after = metrics("raw"), metrics(candidate)
    gains = sum(r["raw"] != r["label"] and r[candidate] == r["label"] for r in rows)
    losses = sum(r["raw"] == r["label"] and r[candidate] != r["label"] for r in rows)
    return {
        "n": len(rows),
        "raw": before,
        "enhanced": after,
        "delta_balanced_accuracy": after["balanced_accuracy"]
        - before["balanced_accuracy"],
        "wrong_to_right": gains,
        "right_to_wrong": losses,
        "prediction_flips": sum(r["raw"] != r[candidate] for r in rows),
    }
