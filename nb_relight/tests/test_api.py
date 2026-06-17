"""Tests tầng HTTP (TestClient) — luồng đọc ngữ cảnh → lắp prompt → gen."""
import io
import numpy as np
import pytest
from PIL import Image

from app.synth import make_scene


def _png(seed=1):
    arr = (np.clip(make_scene(seed=seed).image, 0, 1) * 255).astype("uint8")
    buf = io.BytesIO(); Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("NB_USE_GEMINI", "0")
    monkeypatch.setenv("NB_STORE_DIR", str(tmp_path / "store"))
    import importlib
    import app.config as cfg; importlib.reload(cfg)
    import app.service.app as a; importlib.reload(a)
    from fastapi.testclient import TestClient
    with TestClient(a.app) as c:
        yield c
    importlib.reload(cfg)


def test_health(client):
    r = client.get("/healthz")
    body = r.json()
    assert r.status_code == 200
    assert body["analyzer"] == "mock" and body["banana"] == "mock"


def test_relight_image_out_has_context_header(client):
    r = client.post("/v1/relight", files={"file": ("day.png", _png(), "image/png")})
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.headers["X-NB-Scene-Type"]            # đã nhận diện ngữ cảnh
    out = Image.open(io.BytesIO(r.content)).convert("RGB")
    assert np.asarray(out).mean() < 128            # ảnh tối đi


def test_relight_json_returns_context_and_prompt(client):
    r = client.post("/v1/relight",
                    files={"file": ("day.png", _png(), "image/png")},
                    data={"format": "json"})
    body = r.json()
    assert "context" in body and body["context"]["scene_type"]
    assert "STRUCTURE" in body["prompt_used"]      # prompt đã lắp từ rule
    assert len(body["image_base64"]) > 100


def test_only_file_needed(client):
    # chỉ cần upload file, không truyền gì thêm
    r = client.post("/v1/relight", files={"file": ("day.png", _png(), "image/png")})
    assert r.status_code == 200


def test_recent_log(client):
    client.post("/v1/relight", files={"file": ("d.png", _png(), "image/png")})
    r = client.get("/v1/recent")
    assert r.status_code == 200 and len(r.json()) >= 1


def test_rejects_non_image(client):
    r = client.post("/v1/relight", files={"file": ("a.txt", b"hi", "text/plain")})
    assert r.status_code == 415
