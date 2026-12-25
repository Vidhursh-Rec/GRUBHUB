# Checkpoint 1: Repo Scaffold Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A clean, separate project repo with a working Python environment, safe secret handling, a README and a decisions log.

**Architecture:** One Python package, `grubhub_pipeline`, managed by `uv`. All settings enter through one module, `config.py`, read from environment variables or a local `.env`. Folders for later stages are created only when their checkpoint starts.

**Tech Stack:** Python 3.13, uv, pydantic-settings, pytest, ruff

**Spec:** `docs/superpowers/specs/2026-12-25-grubhub-data-pipeline-design.md`

This plan covers Checkpoint 1 only. Checkpoints 2-10 each get their own plan after Vidhursh approves that stage.

## Global Constraints

- Work only inside `C:\Users\mgvin\Desktop\FoodCo - Project`. The parent folder `C:\Users\mgvin` is another Git repo: never stage, commit or change anything there.
- `requires-python = ">=3.13,<3.14"`.
- Secrets live only in environment variables or `.env`. Never in code, Git, logs or error text.
- The GitHub repo is public. `prompts & inspirations/` is not published, because the PPT is someone else's course material.
- Commits use a GitHub no-reply email, not a personal one.
- No database tables, columns or dbt models in this checkpoint.
- README states: "This is a portfolio project. It is not affiliated with Grubhub." No Grubhub logo.
- README "Verified claims" lists only things that were really run.
- Push only when Vidhursh approves and the GitHub account has write access.

## Review Focus

- A setting is present but blank: treated as missing, not accepted.
- Several settings are missing: all names are reported at once.
- Settings are printed, or loading fails: no secret value appears.
- The code runs from another folder: the project's `.env` and DuckDB path are still found.
- Someone stages `.env`, a DuckDB file or the course PPT: Git ignores it.

---

### Task 1: Separate repo with safe ignore rules

**Files:**
- Create: `.gitignore`, `.gitattributes`, `.python-version`, `pyproject.toml`, `uv.lock` (generated), `src/grubhub_pipeline/__init__.py`
- Test: `tests/test_repo_hygiene.py`

**Interfaces:**
- Produces: importable package `grubhub_pipeline`; commands `uv run pytest` and `uv run ruff check .`

- [ ] **Step 1: Create the repo**

Run `git init -b main` in the project folder.
Verify: `git rev-parse --show-toplevel` prints the project folder, not `C:/Users/mgvin`.

- [ ] **Step 2: Set a private commit email for this repo only**

Get it with `gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"'`, then set it with `git config --local user.email`.

- [ ] **Step 3: Create the package and environment**

`.python-version` is `3.13`. `pyproject.toml`: name `grubhub-pipeline`, version `0.1.0`, src layout, runtime dependency `pydantic-settings`, dev group `pytest` and `ruff`. Run `uv sync`.
Verify: `uv run python -c "import grubhub_pipeline"` exits 0.

- [ ] **Step 4: Write the failing test**

```python
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def is_ignored(path: str) -> bool:
    result = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT)
    return result.returncode == 0


@pytest.mark.parametrize("path", [
    ".env",
    ".env.local",
    "data/warehouse.duckdb",
    "data/warehouse.duckdb.wal",
    "prompts & inspirations/course.pptx",
])
def test_private_files_are_ignored(path):
    assert is_ignored(path)


@pytest.mark.parametrize("path", [".env.example", "uv.lock", "README.md"])
def test_shared_files_are_not_ignored(path):
    assert not is_ignored(path)
```

- [ ] **Step 5: Run it.** `uv run pytest tests/test_repo_hygiene.py` Expected: the 5 private-file cases FAIL.

- [ ] **Step 6: Write `.gitignore`** covering the paths above plus `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/` and `node_modules/`. `.gitattributes` is `* text=auto`.

- [ ] **Step 7: Run it again.** Expected: 8 passed.

- [ ] **Step 8: Commit** by naming each file, including the approved spec and this plan. Message: `chore: set up project repo`.

---

### Task 2: One safe place for settings

**Files:**
- Create: `src/grubhub_pipeline/config.py`, `.env.example`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces:
  - `PROJECT_ROOT: Path`
  - `class ConfigError(Exception)`
  - `class Settings(BaseSettings)` with `supabase_db_url: SecretStr`, `r2_account_id: str`, `r2_access_key_id: SecretStr`, `r2_secret_access_key: SecretStr`, `r2_bucket: str`, `duckdb_path: Path`
  - `load_settings(env_file: Path | None = PROJECT_ROOT / ".env") -> Settings`

- [ ] **Step 1: Write the failing tests**

```python
from pathlib import Path

import pytest

from grubhub_pipeline.config import PROJECT_ROOT, ConfigError, load_settings

VALUES = {
    "SUPABASE_DB_URL": "postgresql://user:db-secret@localhost/app",
    "R2_ACCOUNT_ID": "account",
    "R2_ACCESS_KEY_ID": "key-secret",
    "R2_SECRET_ACCESS_KEY": "r2-secret",
    "R2_BUCKET": "bronze",
}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in [*VALUES, "DUCKDB_PATH"]:
        monkeypatch.delenv(name, raising=False)


def set_all(monkeypatch):
    for name, value in VALUES.items():
        monkeypatch.setenv(name, value)


def test_loads_values_from_environment(monkeypatch):
    set_all(monkeypatch)
    settings = load_settings(env_file=None)
    assert settings.r2_bucket == "bronze"
    assert settings.supabase_db_url.get_secret_value() == VALUES["SUPABASE_DB_URL"]


def test_reports_every_missing_name():
    with pytest.raises(ConfigError) as error:
        load_settings(env_file=None)
    for name in VALUES:
        assert name in str(error.value)


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_value_counts_as_missing(monkeypatch, blank):
    set_all(monkeypatch)
    monkeypatch.setenv("R2_BUCKET", blank)
    with pytest.raises(ConfigError, match="R2_BUCKET"):
        load_settings(env_file=None)


def test_secrets_never_appear_in_text(monkeypatch):
    set_all(monkeypatch)
    assert "secret" not in repr(load_settings(env_file=None)).replace("r2_secret_access_key", "")
    monkeypatch.delenv("R2_BUCKET")
    with pytest.raises(ConfigError) as error:
        load_settings(env_file=None)
    assert "db-secret" not in str(error.value)
    assert "r2-secret" not in str(error.value)
    assert error.value.__cause__ is None
    assert error.value.__suppress_context__


def test_paths_do_not_depend_on_current_folder(monkeypatch, tmp_path):
    set_all(monkeypatch)
    monkeypatch.chdir(tmp_path)
    settings = load_settings(env_file=None)
    assert settings.duckdb_path == PROJECT_ROOT / "data" / "warehouse.duckdb"
    monkeypatch.setenv("DUCKDB_PATH", "data/other.duckdb")
    assert load_settings(env_file=None).duckdb_path == PROJECT_ROOT / "data" / "other.duckdb"


def test_reads_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("\n".join(f"{k}={v}" for k, v in VALUES.items()), encoding="utf-8")
    assert load_settings(env_file=env_file).r2_account_id == "account"


def test_example_file_lists_every_setting_without_secrets():
    lines = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    pairs = dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))
    assert set(pairs) == {*VALUES, "DUCKDB_PATH"}
    assert all(pairs[name] == "" for name in VALUES)
    assert Path(pairs["DUCKDB_PATH"]) == Path("data/warehouse.duckdb")
```

- [ ] **Step 2: Run them.** `uv run pytest tests/test_config.py` Expected: FAIL, module not found.

- [ ] **Step 3: Implement `config.py`.** Strip values and reject blanks. Resolve a relative `duckdb_path` from `PROJECT_ROOT`. Convert pydantic's `ValidationError` to `ConfigError` with setting names only, using `raise ... from None`, because the original error can contain input values.

- [ ] **Step 4: Write `.env.example`** with the six names. Add one comment per service saying where to find the value. R2's comment says to use a token limited to this one bucket.

- [ ] **Step 5: Run everything.** `uv run pytest` Expected: 16 passed. `uv run ruff check .` Expected: no errors.

- [ ] **Step 6: Commit.** Message: `feat: load settings safely from environment`.

---

### Task 3: README and decisions log

**Files:**
- Create: `README.md`, `docs/decisions.md`
- Modify: `docs/superpowers/specs/2026-12-25-grubhub-data-pipeline-design.md` (section 8, Python line)

- [ ] **Step 1: Write `README.md`** with these sections: the idea, the non-affiliation sentence, what is real and what is synthetic, the architecture diagram from spec section 3, setup steps (`uv sync`, copy `.env.example` to `.env`, `uv run pytest`), checkpoint status, OpenStreetMap and WorldPop credits, and "Verified claims" containing only the passing test count.

- [ ] **Step 2: Write `docs/decisions.md`** as a table: date, decision, reason, who decided (Vidhursh, or Claude's proposal approved by Vidhursh). Entries:
  - Real map with synthetic activity
  - Separate OLTP and OLAP databases
  - R2 for raw files and the Gold copy
  - DuckDB file not stored in Git
  - FastAPI as the only data route to the website
  - Dagster for data steps, n8n + Resend for alerts
  - `payments` as its own table
  - Food order addresses drive warehouse zones
  - Child company receives zone totals only
  - Grubhub name with a non-affiliation notice
  - Demo by video, no public hosting
  - Python 3.13

- [ ] **Step 3: Change the spec's Python line** to: "3.13. The planned packages resolved together on it on 2026-12-25."

- [ ] **Step 4: Check setup from a fresh clone.** Clone the local repo into a temporary folder, then run `uv sync` and `uv run pytest` there. Expected: 16 passed.

- [ ] **Step 5: Check what would be public.** `git ls-files` lists no `.env`, `.duckdb`, `.pptx` or anything in `prompts & inspirations/`. `git log --format=%ae` shows only the no-reply address.

- [ ] **Step 6: Commit.** Message: `docs: add README and decisions log`.

---

### Task 4: Publish to GitHub

**Blocked until:** Vidhursh approves the push, and the signed-in GitHub account can write to `Vidhursh-Rec/GRUBHUB`.

- [ ] **Step 1: Check access.** `gh api repos/Vidhursh-Rec/GRUBHUB --jq .permissions.push` Expected: `true`. If `false`, stop and tell Vidhursh.
- [ ] **Step 2: Add the remote and push `main`.**
- [ ] **Step 3: Verify.** `git ls-remote origin main` matches `git rev-parse HEAD`.
