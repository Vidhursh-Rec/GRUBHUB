import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def is_ignored(path: str) -> bool:
    result = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT, check=False)
    return result.returncode == 0


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        ".env.local",
        "data/warehouse.duckdb",
        "data/warehouse.duckdb.wal",
        "prompts & inspirations/course.pptx",
        "course.pptx",
        "docs/course.ppt",
    ],
)
def test_private_files_are_ignored(path):
    assert is_ignored(path)


@pytest.mark.parametrize("path", [".env.example", "uv.lock", "README.md"])
def test_shared_files_are_not_ignored(path):
    assert not is_ignored(path)
