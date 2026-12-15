"""Export one clean Git commit to a new source ZIP; never push or deploy."""

import argparse
import hashlib
import json
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path

from submission_checks import (
    LIMIT,
    REQUIRED,
    SITE_FILES,
    TEXT,
    content_problem,
    path_problem,
)
from verify_bil401 import verify, verify_contents


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def review(archive: Path) -> list[str]:
    findings = []
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise ValueError("Corrupt ZIP")
        files = [entry for entry in bundle.infolist() if not entry.is_dir()]
        names = {entry.filename for entry in files}
        if len(names) != len(files):
            findings.append("Duplicate archive members")
        for missing in sorted(REQUIRED - names):
            findings.append(f"Required source missing: {missing}")
        site = {
            name.removeprefix("site/") for name in names if name.startswith("site/")
        }
        if site != SITE_FILES:
            findings.append("Public site inventory mismatch")
        try:
            verify_contents(bundle.read, names)
        except (ValueError, KeyError, UnicodeDecodeError, TypeError):
            findings.append("Research contents failed integrity checks")
        for entry in files:
            if (
                path_problem(entry.filename)
                or stat.S_ISLNK(entry.external_attr >> 16)
                or entry.file_size >= LIMIT
            ):
                findings.append(f"File/path requires review: {entry.filename}")
                continue
            suffix = Path(entry.filename).suffix.lower()
            if suffix in TEXT:
                data = bundle.read(entry)
                if content_problem(data):
                    findings.append(f"Potential private content: {entry.filename}")
                if suffix == ".ipynb":
                    notebook = json.loads(data)
                    if any(
                        c.get("outputs")
                        or c.get("execution_count") is not None
                        or c.get("attachments")
                        for c in notebook["cells"]
                    ):
                        findings.append(
                            f"Notebook contains generated content: {entry.filename}"
                        )
    return findings


def export(root: Path, output: Path) -> dict:
    root = Path(git(root, "rev-parse", "--show-toplevel")).resolve()
    output = output.resolve()
    if (
        output == root
        or root in output.parents
        or output.suffix != ".zip"
        or output.exists()
    ):
        raise ValueError("Use a new .zip outside the repository")
    if git(root, "status", "--porcelain"):
        raise ValueError("Review and commit pending changes first; nothing exported")
    verify(root)
    commit = git(root, "rev-parse", "HEAD")
    if any(
        line.startswith("160000 ")
        for line in git(root, "ls-tree", "-r", commit).splitlines()
    ):
        raise ValueError("Submodules need an explicit complete delivery")
    with tempfile.TemporaryDirectory(prefix="bil401-export-") as scratch:
        archive = Path(scratch) / "source.zip"
        subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "archive",
                "--format=zip",
                "-o",
                str(archive),
                commit,
            ],
            check=True,
        )
        expected_names = set(
            subprocess.check_output(
                ["git", "-C", str(root), "ls-tree", "-r", "--name-only", "-z", commit]
            )
            .decode()
            .rstrip("\0")
            .split("\0")
        )
        with zipfile.ZipFile(archive) as bundle:
            actual_names = {
                item.filename for item in bundle.infolist() if not item.is_dir()
            }
            if actual_names != expected_names:
                raise ValueError("Commit inventory mismatch in source ZIP")
            for name in sorted(expected_names):
                expected = subprocess.check_output(
                    ["git", "-C", str(root), "show", f"{commit}:{name}"]
                )
                if bundle.read(name) != expected:
                    raise ValueError(f"Commit content mismatch: {name}")
        findings = review(archive)
        if findings:
            raise ValueError("Archive rejected:\n" + "\n".join(findings))
        if archive.stat().st_size >= LIMIT:
            raise ValueError("ZIP must be smaller than 20,000,000 bytes")
        with zipfile.ZipFile(archive) as bundle:
            if bundle.comment.decode() != commit:
                raise ValueError("ZIP comment does not identify the source commit")
            count = sum(not item.is_dir() for item in bundle.infolist())
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as destination, archive.open("rb") as source:
            shutil.copyfileobj(source, destination)
    result = {
        "commit": commit,
        "files": count,
        "bytes": output.stat().st_size,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        export(args.root, args.output)
    except (ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
