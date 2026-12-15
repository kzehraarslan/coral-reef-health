"""Copy only the seven approved public files to a new directory; never deploy."""

import argparse
import shutil
from pathlib import Path

from submission_checks import SITE_FILES, content_problem


def prepare(root: Path, output: Path) -> None:
    source = root / "site"
    output = output.resolve()
    if output == root.resolve() or root.resolve() in output.parents or output.exists():
        raise ValueError("Use a new output directory outside the repository")
    actual = {
        p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()
    }
    if actual != SITE_FILES or any(p.is_symlink() for p in source.rglob("*")):
        raise ValueError("Public site inventory is not allowlisted")
    for name in sorted(SITE_FILES):
        if content_problem((source / name).read_bytes()):
            raise ValueError(f"Public file requires privacy review: {name}")
    output.mkdir(parents=True, exist_ok=False)
    for name in sorted(SITE_FILES):
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, destination)
    print("Prepared seven public files. No upload or deployment performed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = parser.parse_args()
    prepare(args.root, args.output)
