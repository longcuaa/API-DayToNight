"""Tests cho luồng đọc-ngữ-cảnh → lắp-prompt → gen (mock, offline)."""
import numpy as np
import pytest

from app import rules
from app.context_analyzer import MockContextAnalyzer, VALID_SCENES, VALID_FEATURES
from app.schemas import ImageInput
from app.synth import make_scene


# ── rules.build_prompt ───────────────────────────────────────────────────────
def test_build_prompt_contains_all_sections():
    p = rules.build_prompt("office", ["text_signs", "glass_partitions"], mood="dusk")
    assert "STRUCTURE" in p                      # base rule
    assert "office" in p.lower()                 # scene rule
    assert "TEXT" in p and "GLASS" in p          # feature rules
    assert "NEGATIVE" in p                       # negative rule
    assert "6 PM" in p or "dusk" in p            # mood dusk


def test_mood_changes_prompt():
    dusk = rules.build_prompt("indoor", [], mood="dusk")
    night = rules.build_prompt("indoor", [], mood="night")
    assert dusk != night
    assert "late night" in night.lower()


def test_unknown_scene_falls_back():
    p = rules.build_prompt("khong_ton_tai", [], mood="dusk")
    assert rules.SCENE_RULES[rules.DEFAULT_SCENE].split(".")[0][:10] in p


def test_features_only_added_when_present():
    p = rules.build_prompt("office", [], mood="dusk")
    assert "GLASS" not in p                       # không khai báo glass -> không có rule glass


# ── MockContextAnalyzer ──────────────────────────────────────────────────────
def test_analyzer_returns_valid_report():
    rep = MockContextAnalyzer().analyze(make_scene(seed=1))
    assert rep.scene_type in VALID_SCENES
    assert all(f in VALID_FEATURES for f in rep.features)
    assert rep.prompt and "STRUCTURE" in rep.prompt   # đã lắp prompt từ rule


def test_analyzer_prompt_matches_detected_features():
    rep = MockContextAnalyzer().analyze(make_scene(seed=1))
    # mọi feature phát hiện được phải xuất hiện rule tương ứng trong prompt
    for f in rep.features:
        assert rules.FEATURE_RULES[f][:20] in rep.prompt


# ── Pipeline 1 chiều ─────────────────────────────────────────────────────────
@pytest.fixture
def pipe(tmp_path, monkeypatch):
    monkeypatch.setenv("NB_USE_GEMINI", "0")
    monkeypatch.setenv("NB_STORE_DIR", str(tmp_path / "store"))
    import importlib, app.config as cfg
    importlib.reload(cfg)
    from app.pipeline import Pipeline
    return Pipeline(cfg.Settings(use_gemini=False, store_dir=str(tmp_path / "store")))


def test_pipeline_reads_context_and_builds_prompt(pipe):
    res = pipe.relight(make_scene(seed=2).image)
    # đọc được ngữ cảnh
    assert res.context.scene_type in VALID_SCENES
    # đã lắp prompt theo ngữ cảnh
    assert res.prompt == res.context.prompt
    assert "STRUCTURE" in res.prompt
    # đã gen ra ảnh
    assert res.image.shape == make_scene(seed=2).image.shape


def test_pipeline_judge_reports_score(pipe):
    res = pipe.relight(make_scene(seed=3).image)
    assert res.judged is True
    assert 0.0 <= res.score <= 1.0


def test_pipeline_logs_context(pipe):
    pipe.relight(make_scene(seed=4).image)
    log = pipe.recent_log(5)
    assert len(log) >= 1
    assert "scene_type" in log[-1] and "prompt" in log[-1]


def test_mood_night_fixed_via_settings(tmp_path):
    # mood là cố định trong config; dev đặt night -> prompt đổi sang đêm khuya
    from app.config import Settings
    from app.pipeline import Pipeline
    p = Pipeline(Settings(use_gemini=False, mood="night",
                          store_dir=str(tmp_path / "s")))
    res = p.relight(make_scene(seed=5).image)
    assert res.context.mood == "night"
    assert "late night" in res.prompt.lower()
