"""Restore only the frozen validation images from the original Drive/HF sources."""

import argparse
import csv
import io
import shutil
from pathlib import Path

from coral_reef.classification.evaluation import load_validation, sha

REPO = "NMFS-OSI/NOAA-PIFSC-ESD-CORAL-Bleaching-Dataset"
REVISION = "8175d66ef0346795ace415b8b3950ee612ae1463"
BHD_CSV_SHA = "94769dd17c38f07a9e4c2836d2fd2a8258fb615f8fd687b318cf5d871a39a671"
NOAA_CSV_SHA = "c7c4ed0de83079a5e928bd078c7199bc6d263356de66081b204c61c34c3ce433"


def read_manifest(path, digest):
    raw = path.read_bytes()
    if sha(raw) != digest:
        raise ValueError("Frozen preparation manifest hash mismatch.")
    return [
        r
        for r in csv.DictReader(io.StringIO(raw.decode("utf-8")))
        if r["split"] == "val"
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drive", type=Path, default=Path("/content/drive/MyDrive"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    drive = args.drive.resolve()
    project = drive / "AquaEnhance-Research"
    prep = project / "reports/noaa_binary_preparation/20261212T230508Z_a382a62b"
    recorded = (
        project
        / "reports/binary_coral_training/binary_effnet_domain_pilot_v1/MIXED/validation_predictions.csv"
    )
    target = args.output.resolve()
    if target.exists():
        parser.error("Choose a new private output directory.")
    cohort = load_validation(recorded)
    bhd = read_manifest(prep / "bhd_binary_train_val.csv", BHD_CSV_SHA)
    noaa = read_manifest(prep / "noaa_binary_train_val.csv", NOAA_CSV_SHA)
    expected = {(r["domain"], r["uid"], r["label"]) for r in cohort}
    actual = {("BHD", r["sha256"], r["label"]) for r in bhd} | {
        ("NOAA", r["file_sha256"], r["true_label"]) for r in noaa
    }
    if expected != actual or len(bhd) != 194 or len(noaa) != 1490:
        raise ValueError("Validation cohort mismatch.")
    from huggingface_hub import snapshot_download

    # Exact archived validation filenames only. No test or training file patterns.
    local = Path(
        snapshot_download(
            repo_id=REPO,
            repo_type="dataset",
            revision=REVISION,
            allow_patterns=[r["file"] for r in noaa],
            max_workers=4,
        )
    )
    data_root = (drive / "coral_reef_project").resolve()
    paths = []
    for r in bhd:
        p = Path(r["path"])
        if p.is_absolute():
            if "coral_reef_project" not in p.parts:
                raise ValueError("Unexpected BHD path.")
            p = Path(*p.parts[p.parts.index("coral_reef_project") + 1 :])
        path = (data_root / p).resolve()
        if not path.is_relative_to(data_root):
            raise ValueError("Unexpected BHD path.")
        paths.append((path, r["sha256"]))
    for r in noaa:
        # Snapshot cache files may be symlinks to blobs; filenames are from the frozen manifest.
        relative = Path(r["file"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Unexpected NOAA validation path.")
        paths.append((local / relative, r["file_sha256"]))
    for path, digest in paths:
        if sha(path.read_bytes()) != digest:
            raise ValueError("Validation image hash mismatch.")
    target.mkdir(parents=True, exist_ok=False)
    for path, digest in paths:
        shutil.copyfile(path, target / (digest + path.suffix.lower()))
    print(f"Restored {len(paths)} hash-verified validation images; no test access.")


if __name__ == "__main__":
    main()
