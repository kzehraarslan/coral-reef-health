import pytest

from coral_reef.classification.evaluation import match_images, paired_metrics, sha


def test_paired_metrics_gain_loss():
    rows = [
        {"label": "bleached", "raw": "healthy", "v2": "bleached"},
        {"label": "healthy", "raw": "healthy", "v2": "bleached"},
        {"label": "healthy", "raw": "healthy", "v2": "healthy"},
        {"label": "bleached", "raw": "bleached", "v2": "bleached"},
    ]
    result = paired_metrics(rows, "v2")
    assert result["raw"]["balanced_accuracy"] == 0.75
    assert result["enhanced"]["balanced_accuracy"] == 0.75
    assert result["wrong_to_right"] == result["right_to_wrong"] == 1
    assert result["prediction_flips"] == 2


def test_missing_validation_images_never_report_partial(tmp_path):
    path = tmp_path / "image.png"
    path.write_bytes(b"example")
    rows = [{"uid": sha(b"example")}, {"uid": sha(b"missing")}]
    with pytest.raises(ValueError, match="Missing 1"):
        match_images(tmp_path, rows)
    assert match_images(tmp_path, rows[:1]) == {rows[0]["uid"]: path}
