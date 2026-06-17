"""
demo.py — minh họa luồng: đọc ngữ cảnh → lắp prompt → gen 1 ảnh → cleanup → chấm thang.
Chạy: PYTHONPATH=. python -m app.demo   (mock, không cần API key)
"""
from .config import Settings
from .pipeline import Pipeline


def main():
    import os
    os.environ["NB_USE_GEMINI"] = "0"
    pipe = Pipeline(Settings(use_gemini=False, store_dir=".nb_store_demo"))

    from .synth import make_scene
    scene = make_scene(seed=1, name="phong_lam_viec")
    res = pipe.relight(scene.image)
    ctx = res.context

    print("=" * 64)
    print("TẦNG 1 — Context Analyzer đọc ngữ cảnh")
    print("=" * 64)
    print(f"  Loại cảnh  : {ctx.scene_type}")
    print(f"  Nguồn sáng : {ctx.light_sources}")
    print(f"  Đặc điểm   : {ctx.features}")
    print(f"  Mood       : {ctx.mood}")

    print("\n" + "=" * 64)
    print("TẦNG 2 — Gen 1 ảnh  →  CLEANUP (dọn ánh sáng/màu, miễn phí)")
    print("=" * 64)
    print(f"  Đã gen ảnh        : shape={res.image.shape} (full resolution)")
    print(f"  Cleanup áp dụng   : {res.cleaned or '(ảnh đã sạch, không cần dọn)'}")

    print("\n" + "=" * 64)
    print(f"CHẤM THANG 0..4  |  điểm tổng = {res.score:.3f}  |  pass = {res.passed}")
    print("=" * 64)
    for s in res.scores:
        gate = "[GATE]" if s.hard_gate else "      "
        bar = "█" * s.level + "·" * (s.max_level - s.level)
        mark = "✓" if s.passed else "✗"
        print(f"  {gate} {mark} {s.cid:<16} {bar} {s.level}/{s.max_level}  {s.reason}")


if __name__ == "__main__":
    main()
