"""
try_contexts.py — thử mock nhiều ngữ cảnh: ngữ cảnh khác -> prompt khác -> điểm thang.
Chạy: PYTHONPATH=. python try_contexts.py
"""
import os
os.environ["NB_USE_GEMINI"] = "0"
import numpy as np
from app.config import Settings
from app.pipeline import Pipeline


def solid(rgb, h=120, w=160, bright=None):
    img = np.full((h, w, 3), rgb, np.float32)
    if bright:
        y0, y1, x0, x1 = bright
        img[y0:y1, x0:x1] = 0.96
    img += np.random.default_rng(0).normal(0, 0.01, img.shape).astype(np.float32)
    return np.clip(img, 0, 1)


scenes = {
    "A · Văn phòng (trong nhà, có đèn+cửa sổ)": solid([0.55, 0.55, 0.55], bright=(20, 55, 110, 150)),
    "B · Ngoài trời (xanh lá, sáng)":            solid([0.20, 0.50, 0.25]),
    "C · Phòng ngủ (ấm, tối, có đèn ngủ)":       solid([0.38, 0.22, 0.18], bright=(15, 35, 10, 35)),
}

pipe = Pipeline(Settings(use_gemini=False, store_dir=".nb_store_try"))

for title, img in scenes.items():
    res = pipe.relight(img)
    ctx = res.context
    print("=" * 74)
    print(title)
    print(f"  scene_type : {ctx.scene_type}   |   features: {ctx.features or '(không có)'}")
    print(f"  cleanup    : {res.cleaned or '(không cần)'}")
    print(f"  điểm tổng  : {res.score:.3f}  | pass={res.passed}")
    gates = [s for s in res.scores if s.hard_gate]
    softs = [s for s in res.scores if not s.hard_gate]
    print("  GATE : " + "  ".join(f"{s.cid}={s.level}/{s.max_level}" for s in gates))
    print("  SOFT : " + "  ".join(f"{s.cid}={s.level}/{s.max_level}" for s in softs))
print("=" * 74)
print("\n3 ngữ cảnh -> scene_type + features khác nhau -> prompt khác nhau, điểm chấm theo thang 0..4.")
