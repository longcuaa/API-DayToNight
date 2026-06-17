"""
cleanup.py — DỌN ảnh sau khi gen, bằng numpy, MIỄN PHÍ (không gọi model).

Mục tiêu: cho đầu ra "sạch hơn" mà vẫn CHỈ gen 1 ảnh và KHÔNG giảm độ phân giải.
Chỉ chỉnh ÁNH SÁNG và MÀU (photometric), KHÔNG đụng cấu trúc/chữ:
  1. Nén ánh sáng dư  — kéo các điểm còn sáng (đèn sót/chói) xuống.
  2. Khử ám màu lạ    — bớt cyan/tím, đưa về tông đêm xanh tự nhiên.
  3. Làm sâu bóng tối — đưa vùng tối nhất về đen sạch (deep blacks).

Mỗi bước CHỈ áp dụng khi phát hiện lỗi tương ứng (gated), nên ảnh đã sạch sẽ
gần như không bị đụng. `strength` (0..2) điều chỉnh mức can thiệp.

LƯU Ý: cleanup KHÔNG sửa được lỗi cấu trúc hay chữ bị méo do model gen — những
lỗi đó phải xử lý bằng rule/prompt tốt hơn hoặc ghép (composite). Cleanup chỉ
dọn ánh sáng & màu.
"""
from __future__ import annotations
import numpy as np
from .metrics import luminance


def clean(img: np.ndarray, strength: float = 1.0) -> tuple[np.ndarray, list[str]]:
    out = img.astype(np.float32).copy()
    s = float(np.clip(strength, 0.0, 2.0))
    applied: list[str] = []

    # 1) Nén ánh sáng dư (đèn còn sót / chói)
    lum = luminance(out)
    if float((lum > 0.6).mean()) > 0.001:
        knee = 0.5
        comp = max(0.2, 1.0 - 0.5 * s)             # s=1 -> nén còn 50%
        over = np.clip(lum - knee, 0, None)
        target = np.where(lum > knee, knee + over * comp, lum)
        scale = np.where(lum > 1e-6, target / np.maximum(lum, 1e-6), 1.0)
        out = np.clip(out * scale[..., None], 0, 1)
        applied.append("nén ánh sáng dư")

    # 2) Khử ám màu lạ (cyan/tím) -> tông đêm xanh tự nhiên
    r, g, b = (float(out[..., i].mean()) for i in range(3))
    if g > r + 0.04 or b > r + 0.22:
        excess = max(0.0, g - r)
        g_gain = 1.0 - min(0.18, excess) * 0.8 * s
        r_gain = 1.0 + min(0.10, excess) * 0.8 * s
        out[..., 1] *= g_gain
        out[..., 0] *= r_gain
        out = np.clip(out, 0, 1)
        applied.append("khử ám màu")

    # 3) Làm sâu bóng tối nếu còn xám đục
    p2 = float(np.percentile(luminance(out), 2))
    if p2 > 0.04:
        bp = min(0.05, p2 * 0.6) * s
        out = np.clip((out - bp) / max(1e-6, 1 - bp), 0, 1)
        applied.append("làm sâu bóng tối")

    return out, applied
