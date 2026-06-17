"""synth.py — sinh cảnh ban ngày tổng hợp (có đèn + cửa sổ) cho demo/test."""
from __future__ import annotations
import numpy as np
from .schemas import ImageInput


def make_scene(seed: int = 0, h: int = 120, w: int = 160, name: str = "room") -> ImageInput:
    rng = np.random.default_rng(seed)
    img = np.full((h, w, 3), 0.55, np.float32)
    img[int(h * 0.6):int(h * 0.65), :, :] = 0.30          # cạnh bàn
    img[:, int(w * 0.20):int(w * 0.22), :] = 0.25         # khung cửa
    img[int(h * 0.1):int(h * 0.5), int(w * 0.7):int(w * 0.73)] = 0.20  # kệ
    yy, xx = np.ogrid[:h, :w]
    lamp = ((yy - h * 0.3) ** 2 + (xx - w * 0.4) ** 2) < (min(h, w) * 0.08) ** 2
    img[lamp] = 0.98                                      # đèn
    img[int(h * 0.15):int(h * 0.45), int(w * 0.80):int(w * 0.95)] = 0.95  # cửa sổ sáng
    img += rng.normal(0, 0.01, img.shape).astype(np.float32)
    return ImageInput(image=np.clip(img, 0, 1), name=name)
