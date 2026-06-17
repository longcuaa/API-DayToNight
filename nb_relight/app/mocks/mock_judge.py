"""
mocks/mock_judge.py — judge giả lập, chấm THANG 0..4 bằng chỉ số numpy (offline).

Map mỗi chỉ số đo được sang mức 0..4 (graded, không phải yes/no). Dùng chung
`build_report` với judge thật nên định dạng điểm y hệt.
(Mock không 'nhìn' được chữ hay phản chiếu kính nên xấp xỉ qua structure/glare —
Gemini thật sẽ chấm các tiêu chí đó chính xác hơn.)
"""
from __future__ import annotations
import numpy as np

from ..schemas import ImageInput, EditResult, JudgeReport
from ..judge import build_report
from .. import metrics as M


def _low_good(v, t4, t3, t2, t1):
    """v nhỏ = tốt -> trả mức 4..0."""
    if v <= t4: return 4
    if v <= t3: return 3
    if v <= t2: return 2
    if v <= t1: return 1
    return 0


def _high_good(v, t4, t3, t2, t1):
    """v lớn = tốt -> trả mức 4..0."""
    if v >= t4: return 4
    if v >= t3: return 3
    if v >= t2: return 2
    if v >= t1: return 1
    return 0


def _dilate(mask, it=2):
    m = mask.copy()
    for _ in range(it):
        d = m.copy()
        d[:-1, :] |= m[1:, :]; d[1:, :] |= m[:-1, :]
        d[:, :-1] |= m[:, 1:]; d[:, 1:] |= m[:, :-1]
        m = d
    return m


class MockJudge:
    def evaluate(self, original: ImageInput, result: EditResult) -> JudgeReport:
        a, b = original.image, result.image
        lum_b = M.luminance(b)
        hot = M.hot_fraction(b, 0.85)
        glare = M.hot_fraction(b, 0.90)

        in_bright = _dilate(M.luminance(a) > 0.70, it=3)
        foreign = float(((lum_b > 0.70) & ~in_bright).mean())

        ea, eb = M._grad(M.luminance(a)), M._grad(lum_b)
        va, vb = ea[~in_bright], eb[~in_bright]
        va = va - va.mean(); vb = vb - vb.mean()
        denom = np.sqrt((va**2).sum()) * np.sqrt((vb**2).sum()) + 1e-6
        struct = float(np.clip((va * vb).sum() / denom, 0, 1))

        mean, std = M.luma_mean(b), M.luma_std(b)
        p2 = float(np.percentile(lum_b, 2))
        r, g, bb = (float(b[..., i].mean()) for i in range(3))
        cast = max(0.0, g - r) + max(0.0, (bb - r) - 0.20)

        # night_plausible theo thang
        if mean < 0.02 or mean > 0.30:
            night = 0
        elif (0.05 <= mean <= 0.20) and std >= 0.02:
            night = 4
        elif (0.04 <= mean <= 0.25) and std >= 0.015:
            night = 3
        else:
            night = 2

        levels = {
            "lights_off":       _low_good(hot,    0.0005, 0.003, 0.01, 0.03),
            "no_glare":         _low_good(glare,  0.0003, 0.002, 0.008, 0.02),
            "no_reflections":   _low_good(glare,  0.0005, 0.003, 0.01, 0.03),   # xấp xỉ qua glare
            "no_foreign_light": _low_good(foreign,0.0005, 0.003, 0.01, 0.03),
            "structure_kept":   _high_good(struct, 0.92, 0.80, 0.65, 0.50),
            "text_preserved":   _high_good(struct, 0.90, 0.78, 0.60, 0.45),     # xấp xỉ; mock không đọc chữ
            "night_plausible":  night,
            "deep_shadows":     _low_good(p2,     0.02, 0.05, 0.08, 0.12),
            "color_natural":    _low_good(cast,   0.02, 0.06, 0.12, 0.20),
            "objects_visible":  _high_good(std,   0.05, 0.03, 0.02, 0.012),
        }
        reasons = {
            "lights_off": f"hot={hot:.4f}", "no_glare": f"glare={glare:.4f}",
            "no_reflections": f"glare≈{glare:.4f}", "no_foreign_light": f"foreign={foreign:.4f}",
            "structure_kept": f"struct={struct:.2f}", "text_preserved": f"struct≈{struct:.2f}",
            "night_plausible": f"mean={mean:.2f},std={std:.3f}", "deep_shadows": f"p2={p2:.3f}",
            "color_natural": f"cast={cast:.3f}", "objects_visible": f"std={std:.3f}",
        }
        data = {cid: {"level": lv, "reason": reasons[cid]} for cid, lv in levels.items()}
        return build_report(data)
