"""Tests cho rubric thang điểm + mock judge (graded 0..4)."""
import numpy as np

from app.synth import make_scene
from app.schemas import EditResult
from app.mocks.mock_judge import MockJudge
from app.mocks.mock_banana import MockBanana
from app.rubric import CRITERIA, MAX_LEVEL, score_levels


def _level(rep, cid):
    return next(s for s in rep.scores if s.cid == cid)


def test_good_edit_scores_high_and_passes():
    scene = make_scene(seed=1)
    good = ("ban đêm, tắt hết đèn, ánh trăng nhẹ, giữ nguyên bố cục, "
            "không thêm nguồn sáng mới")
    rep = MockJudge().evaluate(scene, MockBanana().edit(scene, good))
    assert rep.passed
    assert rep.score >= 0.7
    assert all(0 <= s.level <= MAX_LEVEL for s in rep.scores)


def test_lights_on_fails_gate():
    scene = make_scene(seed=1)
    # thiếu 'tắt' -> đèn còn sáng -> lights_off mức thấp
    rep = MockJudge().evaluate(scene, MockBanana().edit(
        scene, "ban đêm, ánh trăng, giữ nguyên bố cục, không thêm nguồn sáng"))
    lights = _level(rep, "lights_off")
    assert lights.level < lights.min_pass
    assert not rep.passed


def test_foreign_light_low_level():
    scene = make_scene(seed=1)
    # thiếu 'không thêm' -> mock thêm nguồn sáng lạ
    rep = MockJudge().evaluate(scene, MockBanana().edit(
        scene, "ban đêm, tắt hết đèn, ánh trăng, giữ nguyên bố cục"))
    foreign = _level(rep, "no_foreign_light")
    assert foreign.level < foreign.min_pass
    assert not rep.passed


def test_all_black_fails():
    scene = make_scene(seed=1)
    rep = MockJudge().evaluate(scene, EditResult(np.zeros_like(scene.image), "x", "mock"))
    assert not rep.passed
    assert _level(rep, "night_plausible").level <= 1


def test_score_levels_gate_semantics():
    # mọi gate đạt min_pass, tiêu chí soft = 0 -> passed=True nhưng score < 1
    levels = {c.cid: (c.min_pass if c.hard_gate else 0) for c in CRITERIA}
    score, passed = score_levels(levels)
    assert passed and score < 1.0
    # tụt 1 gate xuống dưới min_pass -> fail
    gate = next(c for c in CRITERIA if c.hard_gate)
    levels[gate.cid] = gate.min_pass - 1
    _, passed2 = score_levels(levels)
    assert not passed2
