"""Shared, conservative checks for local delivery artifacts; no publication."""

import re
from pathlib import PurePosixPath

SITE_FILES = frozenset(
    {
        ".nojekyll",
        "index.html",
        "style.css",
        "site.js",
        "site-config.js",
        "assets/synthetic-original.png",
        "assets/synthetic-a15.png",
    }
)
LIMIT = 20_000_000
BLOCK_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".ipynb_checkpoints",
    "datasets",
    "checkpoints",
    "artifacts",
    "recovery",
    "private",
    "dist",
    "build",
    "coverage",
    ".vite",
}
BLOCK_SUFFIXES = {
    ".pdf",
    ".docx",
    ".pages",
    ".key",
    ".pptx",
    ".pt",
    ".pth",
    ".ckpt",
    ".safetensors",
    ".onnx",
    ".h5",
    ".hdf5",
    ".pkl",
    ".joblib",
    ".npz",
    ".npy",
    ".rar",
    ".zip",
    ".tar",
    ".gz",
    ".pem",
}
TEXT = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".json",
    ".ipynb",
    ".txt",
    ".md",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".html",
    ".css",
    ".sh",
    ".csv",
}
SECRET = re.compile(
    rb"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    rb"sk-[A-Za-z0-9_-]{20,}|(?:AKIA|ASIA)[A-Z0-9]{16}|"
    rb"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"
)
HOST_PATH = re.compile(
    rb"/" rb"Users/[^/\s]+/|" rb"/" rb"home/[^/\s]+/|[A-Za-z]:\\Users\\"
)
REQUIRED = {
    "README.md",
    "AGENTS.md",
    "pyproject.toml",
    ".gitignore",
    "apps/web/package.json",
    "apps/web/package-lock.json",
    "apps/web/src/App.tsx",
    "src/coral_reef/api/app.py",
    "src/coral_reef/preprocessing/pipeline.py",
    "research/notebook_manifest.json",
    "research/evidence/audit.csv",
    "project-management/plan.json",
    "project-management/issues.json",
    "site/index.html",
    "scripts/verify_bil401.py",
}


def path_problem(name: str) -> bool:
    """Return whether a relative archive member is outside the source contract."""
    path = PurePosixPath(name)
    parts = [part.lower() for part in path.parts]
    return (
        not parts
        or path.is_absolute()
        or ".." in path.parts
        or "\\" in name
        or any(part in BLOCK_DIRS or part.startswith(".venv") for part in parts)
        or parts[0] in {"data", "models", "weights", "outputs", "runs"}
        or path.suffix.lower() in BLOCK_SUFFIXES
        or path.name.lower()
        in {
            "kaggle.json",
            "credentials.json",
            "id_rsa",
            "id_ed25519",
            ".ds_store",
            ".env",
        }
        or path.name.lower().startswith(".env.")
        and path.name != ".env.example"
    )


def content_problem(data: bytes) -> bool:
    """Do not disclose any matched value to logs."""
    return bool(SECRET.search(data) or HOST_PATH.search(data))
