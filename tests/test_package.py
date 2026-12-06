"""Smoke tests for imports from the checkout being tested."""

from importlib import import_module
from pathlib import Path


def test_package_is_importable() -> None:
    """Verify package imports belong to this checkout, not another installation."""
    module = import_module("coral_reef")
    assert module.__name__ == "coral_reef"

    source = Path(__file__).resolve().parents[1] / "src" / "coral_reef"
    assert module.__file__ is not None
    assert Path(module.__file__).resolve() == source / "__init__.py"

    pipeline = import_module("coral_reef.preprocessing.pipeline")
    assert pipeline.__file__ is not None
    assert Path(pipeline.__file__).resolve() == source / "preprocessing" / "pipeline.py"
