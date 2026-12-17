"""Secrets from files and serving the built frontend (the single Docker image)."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import config
from app.spa import mount_frontend


def _settings(monkeypatch, env: dict[str, str]):
    for name in config.Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
        monkeypatch.delenv(f"{name.upper()}_FILE", raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return config.Settings(**config._from_files())


def test_secret_files(monkeypatch, tmp_path):
    (tmp_path / "admin").write_text("t0p-secret\n")
    (tmp_path / "db").write_text("p@ss/word:1\n")
    s = _settings(monkeypatch, {
        "ADMIN_PASSWORD_FILE": str(tmp_path / "admin"),
        "DATABASE_URL": "postgresql+psycopg://smash@db:5432/smash",
        "DATABASE_PASSWORD_FILE": str(tmp_path / "db"),
    })
    assert s.admin_password == "t0p-secret"
    assert s.database_url == "postgresql+psycopg://smash:p%40ss%2Fword%3A1@db:5432/smash"


def test_secret_file_and_value_conflict(monkeypatch, tmp_path):
    (tmp_path / "admin").write_text("a")
    with pytest.raises(RuntimeError, match="not both"):
        _settings(monkeypatch, {"ADMIN_PASSWORD": "b", "ADMIN_PASSWORD_FILE": str(tmp_path / "admin")})


def test_missing_secret_file(monkeypatch, tmp_path):
    with pytest.raises(RuntimeError, match="ADMIN_PASSWORD_FILE"):
        _settings(monkeypatch, {"ADMIN_PASSWORD_FILE": str(tmp_path / "nope")})


def test_serves_frontend(tmp_path):
    (tmp_path / "200.html").write_text("<shell>")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    (tmp_path / "_nuxt").mkdir()
    (tmp_path / "_nuxt" / "app.js").write_text("js")
    (tmp_path.parent / "outside.txt").write_text("nope")

    app = FastAPI()

    @app.get("/api/health")
    def health():
        return {"ok": True}

    mount_frontend(app, str(tmp_path))
    c = TestClient(app)

    assert c.get("/api/health").json() == {"ok": True}
    assert c.get("/api/unknown").status_code == 404
    assert c.get("/").text == "<shell>"
    assert c.get("/tournament/3").text == "<shell>"
    assert c.get("/favicon.svg").text == "<svg/>"
    js = c.get("/_nuxt/app.js")
    assert js.text == "js" and "immutable" in js.headers["cache-control"]
    assert c.get("/_nuxt/missing.js").status_code == 404
    assert c.get("/..%2Foutside.txt").text == "<shell>"
