"""Tests cho bước cleanup (numpy, miễn phí)."""
import numpy as np
from app import cleanup


def test_darkens_residual_highlights():
    img = np.full((40, 40, 3), 0.10, np.float32)
    img[5:10, 5:10] = 0.95                       # đèn còn sót / chói
    out, applied = cleanup.clean(img, 1.0)
    assert "nén ánh sáng dư" in applied
    assert out[5:10, 5:10].mean() < img[5:10, 5:10].mean()


def test_fixes_color_cast():
    img = np.zeros((40, 40, 3), np.float32)
    img[..., 0] = 0.10; img[..., 1] = 0.22; img[..., 2] = 0.30   # ám cyan
    out, applied = cleanup.clean(img, 1.0)
    assert "khử ám màu" in applied
    gr_before = img[..., 1].mean() - img[..., 0].mean()
    gr_after = out[..., 1].mean() - out[..., 0].mean()
    assert gr_after < gr_before                  # khoảng cách G-R thu hẹp


def test_clean_balanced_image_no_highlight_compression():
    rng = np.random.default_rng(0)
    img = np.clip(0.08 + rng.normal(0, 0.02, (40, 40, 3)), 0, 0.2).astype(np.float32)
    out, applied = cleanup.clean(img, 1.0)
    assert "nén ánh sáng dư" not in applied      # không có vùng sáng -> không nén


def test_strength_zero_changes_little():
    img = np.full((30, 30, 3), 0.1, np.float32)
    img[2:6, 2:6] = 0.9
    out, _ = cleanup.clean(img, 0.0)
    assert np.allclose(out, np.clip(img, 0, 1), atol=0.02)
