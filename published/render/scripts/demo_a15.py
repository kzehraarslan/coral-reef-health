"""Run the recovered A15 implementation; no data or weights are bundled."""

import argparse
from pathlib import Path

import cv2

from coral_reef.preprocessing.pipeline import preprocess_underwater


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    bgr = cv2.imread(str(args.input), cv2.IMREAD_COLOR)
    if bgr is None:
        p.error("Input must be a decodable image.")
    result = preprocess_underwater(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    if not cv2.imwrite(str(args.output), cv2.cvtColor(result, cv2.COLOR_RGB2BGR)):
        raise RuntimeError("Output could not be written.")
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
