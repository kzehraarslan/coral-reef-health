"""Run fixed original vs V1 vs V2 comparison; private inputs/outputs only."""

import argparse
import json
from dataclasses import asdict
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

from coral_reef.classification.evaluation import (
    load_validation,
    match_images,
    paired_metrics,
    sha,
)
from coral_reef.classification.inference import MODEL_ID, load_classifier
from coral_reef.preprocessing.adaptive_selector import (
    enhance_adaptive,
    load_frozen_selector,
)
from coral_reef.preprocessing.pipeline import PreprocessingConfig, preprocess_underwater


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--classifier", type=Path, required=True)
    parser.add_argument("--adaptive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--validation-csv", type=Path)
    parser.add_argument("--images", type=Path)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo == bool(args.validation_csv or args.images) or (
        not args.demo and not (args.validation_csv and args.images)
    ):
        parser.error("Choose --demo OR both --validation-csv and --images.")
    if args.output.exists():
        parser.error("Choose a new private output path.")
    torch.set_num_threads(1)
    cv2.setNumThreads(1)
    classifier = load_classifier(args.classifier)
    selector = load_frozen_selector(args.adaptive)
    if args.demo:
        assets = Path(__file__).resolve().parents[1] / "apps/web/public/assets"
        paths = sorted(assets.glob("reef-*.png"))
        if len(paths) != 3:
            raise ValueError("Expected the three demo images.")
        cohort = [{"uid": sha(p.read_bytes()), "name": p.name} for p in paths]
        matched = {r["uid"]: p for r, p in zip(cohort, paths, strict=True)}
    else:
        cohort = load_validation(args.validation_csv)
        matched = match_images(args.images, cohort)
    results = []
    for row in cohort:
        raw = matched[row["uid"]].read_bytes()
        if sha(raw) != row["uid"]:
            raise ValueError("Image changed after matching.")
        # Exact training preprocessing: PIL convert('RGB'), no EXIF transform.
        with Image.open(BytesIO(raw)) as im:
            rgb = np.asarray(im.convert("RGB"))
        v1 = preprocess_underwater(rgb, PreprocessingConfig(wb_strength=0.5))
        v2 = enhance_adaptive(rgb, selector)
        preds = {
            name: asdict(classifier.predict(img))
            for name, img in [("raw", rgb), ("v1", v1), ("v2", v2.image)]
        }
        result = {
            "uid": row["uid"],
            "v2_method": v2.method,
            "scores": preds,
            **{name: pred["label"] for name, pred in preds.items()},
        }
        if args.demo:
            result["name"] = row["name"]
        else:
            result.update({k: row[k] for k in ("domain", "label", "group")})
            result["historical_label_agrees"] = result["raw"] == row["prediction"]
        results.append(result)
    report = {
        "model_id": MODEL_ID,
        "scope": "demo_only_no_accuracy"
        if args.demo
        else "frozen_validation_not_independent_test",
        "adaptive_sha256": sha(args.adaptive.read_bytes()),
        "classifier_sha256": sha(args.classifier.read_bytes()),
        "n": len(results),
        "results": results,
    }
    if not args.demo:
        report["domains"] = {
            domain: {
                method: paired_metrics(
                    [r for r in results if r["domain"] == domain], method
                )
                for method in ("v1", "v2")
            }
            for domain in ("BHD", "NOAA")
        }
        report["historical_raw_label_agreement"] = sum(
            r["historical_label_agrees"] for r in results
        ) / len(results)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(f"Completed {len(results)} paired inputs; {report['scope']}.")


if __name__ == "__main__":
    main()
