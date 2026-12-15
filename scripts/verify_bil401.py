"""Verify research records from checkout or ZIP bytes, without notebook execution."""

import argparse
import csv
import hashlib
import io
import json
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from submission_checks import content_problem


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_contents(read: Callable[[str], bytes], names: set[str]) -> None:
    """Bind the 45/77 inventory and digests to the bytes actually distributed."""
    base = "research/"
    records = list(
        csv.DictReader(io.StringIO(read(base + "evidence/audit.csv").decode("utf-8")))
    )
    if len(records) != 77:
        raise ValueError("Expected 77 evidence rows")
    seen = set()
    for record in records:
        relative = PurePosixPath(record["report"]) / record["file"]
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or relative in seen
            or "\\" in str(relative)
        ):
            raise ValueError("Invalid or duplicate evidence record")
        seen.add(relative)
        data = read(base + "evidence/" + relative.as_posix())
        if sha(data) != record["sha256"] or len(data) != int(record["bytes"]):
            raise ValueError(f"Evidence mismatch: {relative}")
        status = record["status"]
        if status == "HASH_VERIFIED" and record["sha256"] != record["expected"]:
            raise ValueError(f"Previous hash mismatch: {relative}")
        if status not in {"HASH_VERIFIED", "SUMMARY_RECORDED"}:
            raise ValueError("Unknown audit status")
    actual_evidence = {n for n in names if n.startswith(base + "evidence/")} - {
        base + "evidence/audit.csv",
        base + "evidence/export_summary.json",
    }
    if actual_evidence != {base + "evidence/" + n.as_posix() for n in seen}:
        raise ValueError("Evidence inventory differs from audit")
    manifest = json.loads(read(base + "notebook_manifest.json"))
    if len(manifest) != 45 or len({r["file"] for r in manifest}) != 45:
        raise ValueError("Expected 45 unique notebook records")
    actual = {n for n in names if n.startswith(base + "notebooks/")}
    if actual != {base + "notebooks/" + r["file"] for r in manifest}:
        raise ValueError("Notebook inventory differs from manifest")
    for record in manifest:
        name = record["file"]
        if PurePosixPath(name).name != name or "\\" in name:
            raise ValueError("Notebook record must be a filename")
        data = read(base + "notebooks/" + name)
        if sha(data) != record["stripped_sha256"] or content_problem(data):
            raise ValueError(f"Notebook content mismatch: {name}")
        notebook = json.loads(data)
        if len(notebook["cells"]) != record["cell_count"]:
            raise ValueError(f"Cell count mismatch: {name}")
        for cell in notebook["cells"]:
            if (
                cell.get("outputs")
                or cell.get("execution_count") is not None
                or cell.get("attachments")
            ):
                raise ValueError(f"Notebook contains generated content: {name}")


def verify(root: Path) -> None:
    entries = list((root / "research").rglob("*"))
    if any(p.is_symlink() for p in entries):
        raise ValueError("Research publication files cannot be symlinks")
    names = {p.relative_to(root).as_posix() for p in entries if p.is_file()}
    verify_contents(lambda n: (root / n).read_bytes(), names)
    print("PASS: 77 evidence files and 45 stripped notebooks; no training/inference.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    verify(parser.parse_args().root.resolve())
