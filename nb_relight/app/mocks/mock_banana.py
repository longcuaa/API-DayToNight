"""
mocks/mock_banana.py — Nano Banana giả lập, tất định, chạy CPU.

Phản ứng theo TỪ KHÓA trong prompt và tái hiện đúng các lỗi mà rubric bắt:
  * thiếu "tắt"        -> đèn còn sáng (trượt lights_off / no_glare)
  * thiếu "ánh trăng"  -> đen tuyền (trượt night_plausible)
  * thiếu "giữ nguyên" -> lệch cảnh (trượt same_scene)
  * thiếu "không thêm" -> tự ý thêm 1 nguồn sáng lạ (trượt no_foreign_light)
Một prompt đầy đủ mới qua hết -> vòng lặp có gradient thật để leo.
"""
from __future__ import annotations
import numpy as np

from ..schemas import ImageInput, EditResult
from ..metrics import luminance

_DARK = ("đêm", "tối", "night", "dark", "nighttime", "twilight")
_OFF = ("tắt", "turn off", "lights off", "unlit", "inactive", "powered off")
_RESIDUAL = ("ánh trăng", "ánh sáng nền", "moonlight", "ambient", "twilight", "low-light")
_STRUCT = ("giữ nguyên", "bố cục", "preserve", "same scene", "keep the exact", "do not deform")
_NOFOREIGN = ("không thêm", "no new", "chỉ giữ", "invented lights", "phantom", "do not invent", "do not add")


def _has(p, cues): 
    pl = p.lower()
    return any(c in pl for c in cues)


class MockBanana:
    model = "mock-banana"

    def edit(self, scene: ImageInput, prompt: str) -> EditResult:
        img = scene.image.astype(np.float32).copy()
        H, W, _ = img.shape
        mask = luminance(scene.image) > 0.80          # nguồn sáng gốc

        dark = _has(prompt, _DARK)
        off = _has(prompt, _OFF)
        residual = _has(prompt, _RESIDUAL)
        struct = _has(prompt, _STRUCT)
        nofor = _has(prompt, _NOFOREIGN)

        target = 0.12 if (dark and residual) else (0.03 if dark else 0.34)
        cur = float(luminance(img).mean()) + 1e-6
        img *= target / cur

        if not struct:                                # lệch cảnh
            img = np.roll(img, shift=max(4, W // 30), axis=1)

        if residual:                                  # ánh trăng -> còn texture
            yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(0, 1, W)[None, :]
            img += (0.06 * (1 - yy) + 0.05 * xx)[..., None]
        else:                                         # sụp tương phản -> đen tuyền
            m = img.mean(); img = m + (img - m) * 0.25

        if off:
            img[mask] *= 0.04
        else:
            img[mask] = 0.97                          # đèn còn sáng / chói

        if not nofor:                                 # thêm nguồn sáng lạ
            yy, xx = np.ogrid[:H, :W]
            blob = ((yy - int(H * 0.8))**2 + (xx - int(W * 0.15))**2) < (min(H, W) * 0.06)**2
            img[blob] = 0.95

        img = np.clip(img, 0, 1)
        return EditResult(image=img, prompt=prompt, model=self.model)
