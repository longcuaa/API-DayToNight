"""
metrics.py — đo lường thuần numpy. Dùng bởi MOCK judge để trả lời bộ câu hỏi
một cách tất định (không cần gọi LLM khi test). Judge THẬT thì hỏi Gemini.
"""
from __future__ import annotations
import numpy as np


def luminance(img: np.ndarray) -> np.ndarray:
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114


def luma_mean(img): return float(luminance(img).mean())
def luma_std(img): return float(luminance(img).std())
def hot_fraction(img, thr=0.85): return float((luminance(img) > thr).mean())


def _grad(g):
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, :-1] = np.diff(g, axis=1); gy[:-1, :] = np.diff(g, axis=0)
    return np.sqrt(gx * gx + gy * gy)


def structure_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Tương quan bản đồ cạnh — bất biến độ sáng, đo 'cùng cảnh'."""
    ea, eb = _grad(luminance(a)), _grad(luminance(b))
    ea = (ea - ea.mean()); eb = (eb - eb.mean())
    denom = np.sqrt((ea**2).sum()) * np.sqrt((eb**2).sum()) + 1e-6
    return float(np.clip((ea * eb).sum() / denom, 0, 1))
