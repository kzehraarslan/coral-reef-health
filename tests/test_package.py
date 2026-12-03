"""Smoke tests for the coral reef analysis package."""

from importlib import import_module


def test_package_is_importable() -> None:
    """Verify that the installed project package can be imported."""
    module = import_module("coral_reef")
    assert module.__name__ == "coral_reef"
