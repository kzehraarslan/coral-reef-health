"""Behavioral checks for research integrity, report alignment and source delivery."""

import hashlib
import importlib
import json
import shutil
import stat
import subprocess
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def tools(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    return (
        importlib.import_module("submission_checks"),
        importlib.import_module("verify_bil401"),
        importlib.import_module("prepare_site"),
        importlib.import_module("export_bil401_submission"),
    )


def test_research_evidence_and_notebooks_pass_without_execution(tools):
    tools[1].verify(ROOT)


def test_tampered_evidence_is_rejected(tmp_path, tools):
    shutil.copytree(ROOT / "research", tmp_path / "research")
    victim = tmp_path / "research/evidence/uieb_final/primary_result.json"
    victim.write_text("{}")
    with pytest.raises(ValueError, match="Evidence mismatch"):
        tools[1].verify(tmp_path)


def test_notebook_output_is_rejected_even_with_updated_digest(tmp_path, tools):
    shutil.copytree(ROOT / "research", tmp_path / "research")
    manifest = tmp_path / "research/notebook_manifest.json"
    rows = json.loads(manifest.read_text())
    path = tmp_path / "research/notebooks" / rows[0]["file"]
    notebook = json.loads(path.read_text())
    cell = next(c for c in notebook["cells"] if c["cell_type"] == "code")
    cell["outputs"] = [{"output_type": "stream", "name": "stdout", "text": ["private"]}]
    path.write_text(json.dumps(notebook))
    rows[0]["stripped_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="generated content"):
        tools[1].verify(tmp_path)


def test_work_packages_match_approved_report_table_10():
    expected = [
        ("WP1", "Problem ve kapsam", "2026-10-01", "2026-10-15"),
        ("WP2", "Çözüm yaklaşımı", "2026-10-16", "2026-10-31"),
        ("WP3", "Algoritma tasarımı", "2026-11-01", "2026-11-15"),
        ("WP4", "Veri ve deney tasarımı", "2026-11-16", "2026-11-30"),
        ("WP5", "Prototip ve deneyler", "2026-12-01", "2026-12-15"),
        ("WP6", "Adaptif servis entegrasyonu", "2026-12-16", "2026-12-23"),
        ("WP7", "Sistem entegrasyonu ve test", "2026-12-24", "2026-12-31"),
        ("WP8", "Son doğrulama ve raporlama", "2027-01-01", "2027-01-10"),
    ]
    plan = json.loads((ROOT / "project-management/plan.json").read_text())
    assert plan["final_target"] == "2027-01-10"
    assert [
        (r["id"], r["name"], r["start"], r["end"]) for r in plan["work_packages"]
    ] == expected
    issues = json.loads((ROOT / "project-management/issues.json").read_text())
    markdown = (ROOT / "project-management/ISSUES.md").read_text()
    site = (ROOT / "site/index.html").read_text()
    assert len(issues) == 8
    for record, issue in zip(plan["work_packages"], issues, strict=True):
        assert issue["title"] == record["id"] + " — " + record["name"]
        for value in [record["period"], record["name"], record["expected_output"]]:
            assert value in issue["body"] or value in issue["title"]
            assert value in markdown
            assert value in site
        if record["id"] in {"WP6", "WP7", "WP8"}:
            assert issue["status_hint"] == "open"
    assert "Şubat–Haziran" not in site + markdown + json.dumps(
        issues, ensure_ascii=False
    )


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.references = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for key in ["src", "href"]:
            if key in attrs:
                self.references.append(attrs[key])


def test_public_site_has_valid_anchors_assets_and_only_safe_files(tools):
    source = ROOT / "site"
    files = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    assert files == tools[0].SITE_FILES
    parser = Links()
    parser.feed((source / "index.html").read_text())
    assert len(parser.ids) == len(set(parser.ids))
    for ref in parser.references:
        if ref.startswith("#"):
            assert ref[1:] in parser.ids
        elif not urlsplit(ref).scheme:
            assert (source / ref).is_file()
    assert (source / "assets/synthetic-original.png").read_bytes() == (
        ROOT / "tests/fixtures/synthetic_rgb.png"
    ).read_bytes()
    assert (source / "assets/synthetic-a15.png").read_bytes() == (
        ROOT / "tests/fixtures/synthetic_direct_gamma_default.png"
    ).read_bytes()
    assert (ROOT / "apps/web/public/assets/original.png").read_bytes() == (
        ROOT / "tests/fixtures/synthetic_rgb.png"
    ).read_bytes()


def test_site_preparation_is_allowlisted_and_never_overwrites(tmp_path, tools):
    output = tmp_path / "public"
    tools[2].prepare(ROOT, output)
    assert {
        p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()
    } == tools[0].SITE_FILES
    with pytest.raises(ValueError, match="new output"):
        tools[2].prepare(ROOT, output)
    with pytest.raises(ValueError, match="new output"):
        tools[2].prepare(ROOT, ROOT / "public")


def test_site_preparation_rejects_unapproved_file(tmp_path, tools):
    local = tmp_path / "source"
    shutil.copytree(ROOT / "site", local / "site")
    (local / "site/private.md").write_text("internal")
    with pytest.raises(ValueError, match="allowlisted"):
        tools[2].prepare(local, tmp_path / "output")


@pytest.mark.parametrize(
    "name",
    [
        ".venv-web/lib/module.py",
        "artifacts/qa/result.json",
        "dist/index.html",
        "private/report.pdf",
        "report.pdf",
        "data/sample.png",
        "models/best.pt",
        ".env.local",
        "kaggle.json",
        "../outside.py",
        "/absolute.py",
        "apps/web/node_modules/library.js",
        "archive.zip",
    ],
)
def test_archive_rejects_private_and_generated_paths(tools, name):
    assert tools[0].path_problem(name)


@pytest.mark.parametrize(
    "name",
    ["src/coral_reef/models/model.py", "research/evidence/audit.csv", ".env.example"],
)
def test_archive_preserves_legitimate_source_paths(tools, name):
    assert not tools[0].path_problem(name)


def test_privacy_scan_detects_values_without_exposing_them(tools):
    assert tools[0].content_problem(b"github_" + b"pat_" + b"A" * 32)
    assert tools[0].content_problem(b"/" + b"Users/person/project/file.py")
    assert tools[0].content_problem(b"/" + b"home/person/project/file.py")
    assert not tools[0].content_problem(b"relative/path.py")


@pytest.fixture
def clean_repo(tmp_path, tools):
    root = tmp_path / "repository"
    root.mkdir()
    for name in tools[0].REQUIRED | {"site/" + n for n in tools[0].SITE_FILES}:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fixture source")
    shutil.copyfile(ROOT / ".gitattributes", root / ".gitattributes")
    # Use genuine sanitized records so archive preparation can verify integrity.
    shutil.copytree(ROOT / "research", root / "research", dirs_exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "--all"], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=Archive Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-q",
            "-m",
            "Create disposable archive test fixture",
        ],
        check=True,
    )
    return root


def test_export_is_bound_to_clean_commit_and_rejects_existing_target(
    tmp_path, tools, clean_repo
):
    output = tmp_path / "source.zip"
    result = tools[3].export(clean_repo, output)
    assert result["bytes"] < 20_000_000
    with zipfile.ZipFile(output) as bundle:
        assert bundle.comment.decode() == result["commit"]
        assert bundle.read("README.md") == b"fixture source"
    original = output.read_bytes()
    with pytest.raises(ValueError, match="new .zip"):
        tools[3].export(clean_repo, output)
    assert output.read_bytes() == original
    (clean_repo / "untracked.txt").write_text("pending")
    with pytest.raises(ValueError, match="pending changes"):
        tools[3].export(clean_repo, tmp_path / "dirty.zip")
    assert not (tmp_path / "dirty.zip").exists()


def test_archive_review_rejects_symlink_and_notebook_output(tmp_path, tools):
    archive = tmp_path / "unsafe.zip"
    entry = zipfile.ZipInfo("linked.py")
    entry.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr(entry, "outside.py")
        bundle.writestr(
            "research/notebooks/unsafe.ipynb", json.dumps({"cells": [{"outputs": [1]}]})
        )
    findings = tools[3].review(archive)
    assert "File/path requires review: linked.py" in findings
    assert (
        "Notebook contains generated content: research/notebooks/unsafe.ipynb"
        in findings
    )


def test_archive_cannot_pass_with_only_manifest_placeholders(tmp_path, tools):
    archive = tmp_path / "incomplete.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for name in tools[0].REQUIRED | {"site/" + n for n in tools[0].SITE_FILES}:
            bundle.writestr(name, "placeholder")
    assert "Research contents failed integrity checks" in tools[3].review(archive)


@pytest.mark.parametrize(
    "attribute", ["research/notebooks/* export-ignore", "README.md export-subst"]
)
def test_export_rejects_git_archive_transformations(
    tmp_path, tools, clean_repo, attribute
):
    (clean_repo / ".gitattributes").write_text(attribute + "\n")
    if "export-subst" in attribute:
        (clean_repo / "README.md").write_text("$Format:%H$")
    subprocess.run(
        ["git", "-C", str(clean_repo), "add", "--", ".gitattributes", "README.md"],
        check=True,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(clean_repo),
            "-c",
            "user.name=Archive Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-q",
            "-m",
            "Add archive transformation test fixture",
        ],
        check=True,
    )
    with pytest.raises(ValueError, match="Commit (inventory|content) mismatch"):
        tools[3].export(clean_repo, tmp_path / "transformed.zip")
    assert not (tmp_path / "transformed.zip").exists()


def test_research_bytes_survive_autocrlf_checkout(tmp_path, clean_repo):
    checkout = tmp_path / "windows-line-ending-policy"
    subprocess.run(
        [
            "git",
            "-c",
            "core.autocrlf=true",
            "clone",
            "-q",
            "--no-local",
            str(clean_repo),
            str(checkout),
        ],
        check=True,
    )
    for source in (ROOT / "research").rglob("*"):
        if source.is_file():
            relative = source.relative_to(ROOT)
            assert (checkout / relative).read_bytes() == source.read_bytes(), str(
                relative
            )
