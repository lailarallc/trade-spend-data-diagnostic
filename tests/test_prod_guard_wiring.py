"""The prod guard sits in front of the Postgres read in scripts/extract_from_postgres.py.

The script reads DATABASE_URL, else localhost:5432 -- a `fly proxy` tunnel to
production when one is open. These tests fake a flyctl listener and assert
nothing connects.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import prod_guard  # noqa: E402

psycopg2 = pytest.importorskip("psycopg2")


def _load_extract(monkeypatch, database_url):
    for var in ("ALLOW_PROD_DB", "DATABASE_URL", "PGHOST", "PGPORT"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("PGUSER", "some_reader")
    monkeypatch.setenv("PGPASSWORD", "not-a-real-password")
    if database_url:
        monkeypatch.setenv("DATABASE_URL", database_url)
    spec = importlib.util.spec_from_file_location("extract_from_postgres", SCRIPTS / "extract_from_postgres.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def fly_tunnel(monkeypatch):
    monkeypatch.setattr(prod_guard, "_listener", lambda port: "flyctl")
    monkeypatch.setattr(psycopg2, "connect", lambda *a, **kw: pytest.fail("connected"))


def test_database_url_refuses_fly_tunnel(fly_tunnel, monkeypatch):
    mod = _load_extract(monkeypatch, "postgresql://localhost:5432/db")
    with pytest.raises(prod_guard.ProdDatabaseError):
        mod.extract()


def test_localhost_default_refuses_fly_tunnel(fly_tunnel, monkeypatch):
    mod = _load_extract(monkeypatch, None)
    with pytest.raises(prod_guard.ProdDatabaseError):
        mod.extract()


def test_postgres_password_alone_is_not_a_credential(monkeypatch, tmp_path):
    """POSTGRES_PASSWORD is not read; without PGPASSWORD, a pgpass file or
    DATABASE_URL the script stops before the guard (DECISIONS 2026-12-16)."""
    mod = _load_extract(monkeypatch, None)
    monkeypatch.delenv("PGPASSWORD", raising=False)
    monkeypatch.setenv("POSTGRES_PASSWORD", "sentinel-not-a-password")
    monkeypatch.setenv("PGPASSFILE", str(tmp_path / "missing.pgpass"))
    monkeypatch.setattr(prod_guard, "check", lambda url: pytest.fail("reached the guard"))
    with pytest.raises(SystemExit):
        mod.extract()


def test_pgpass_file_counts_as_a_credential(monkeypatch, tmp_path):
    mod = _load_extract(monkeypatch, None)
    monkeypatch.delenv("PGPASSWORD", raising=False)
    pgpass = tmp_path / "pgpass.conf"
    pgpass.write_text("")
    monkeypatch.setenv("PGPASSFILE", str(pgpass))
    assert mod.has_credentials()


def test_no_user_is_not_a_login(monkeypatch):
    mod = _load_extract(monkeypatch, None)
    monkeypatch.delenv("PGUSER", raising=False)
    monkeypatch.setattr(prod_guard, "check", lambda url: pytest.fail("reached the guard"))
    with pytest.raises(SystemExit):
        mod.extract()


def test_no_default_names_the_superuser(monkeypatch):
    assert "postgres@" not in _load_extract(monkeypatch, None).DB_URL
