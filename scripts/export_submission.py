"""Backward-compatible CLI for the reviewed BIL401 source exporter."""

import argparse
from pathlib import Path

from export_bil401_submission import export

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export(Path.cwd(), args.output)
