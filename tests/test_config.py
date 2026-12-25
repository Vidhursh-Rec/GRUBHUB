import inspect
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
    assert error.value.__context__ is None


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


def test_default_env_file_is_in_the_project_folder():
    default = inspect.signature(load_settings).parameters["env_file"].default
    assert default == PROJECT_ROOT / ".env"


def test_wrongly_encoded_env_file_gives_a_safe_error(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("R2_SECRET_ACCESS_KEY=r2-secret", encoding="utf-16")
    with pytest.raises(ConfigError, match="UTF-8") as error:
        load_settings(env_file=env_file)
    assert error.value.__context__ is None
