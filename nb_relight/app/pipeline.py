"""
pipeline.py — orchestrator luồng MỘT CHIỀU, MỘT LẦN GEN:

    ảnh
     → Context Analyzer ĐỌC ngữ cảnh
     → rules.build_prompt LẮP prompt riêng cho ngữ cảnh đó
     → Nano Banana GEN 1 ảnh (full resolution, KHÔNG giảm chất lượng)
     → cleanup DỌN ảnh bằng numpy (miễn phí) cho sạch hơn (ánh sáng/màu)
     → (tùy chọn) LLM-judge CHẤM THANG 0..4 nhiều tiêu chí — báo cáo, KHÔNG lặp
     → trả ảnh

CHỈ gen 1 lần. KHÔNG best-of-N, KHÔNG lặp viết lại prompt. "Sạch hơn" đến từ
bộ rule tốt + bước cleanup photometric, không phải từ gen nhiều lần.
"""
from __future__ import annotations
import numpy as np

from .config import Settings, DEFAULT
from .schemas import ImageInput, EditResult, GenerationResult
from .factory import build_banana, build_analyzer, build_judge_optional
from .store import Store
from . import cleanup as _cleanup


class Pipeline:
    def __init__(self, settings: Settings = DEFAULT):
        self.settings = settings
        self.store = Store(settings.store_dir)
        self.analyzer = build_analyzer(settings)      # tầng 1: đọc ngữ cảnh
        self.banana = build_banana(settings)          # tầng 2: gen ảnh
        self.judge = build_judge_optional(settings)   # chấm thang (có thể None)

    def relight(self, image: np.ndarray) -> GenerationResult:
        scene = ImageInput(image=image, name="upload")

        # TẦNG 1 — đọc ngữ cảnh và LẮP prompt từ rule
        context = self.analyzer.analyze(scene)

        # TẦNG 2 — GEN 1 ảnh (full resolution)
        edit = self.banana.edit(scene, context.prompt)
        img = edit.image
        cleaned: list[str] = []

        # CLEANUP — dọn ánh sáng/màu bằng numpy (miễn phí), giữ nguyên cấu trúc & độ phân giải
        if self.settings.enable_cleanup:
            img, cleaned = _cleanup.clean(img, self.settings.cleanup_strength)

        result = GenerationResult(image=img, context=context, prompt=context.prompt,
                                  cleaned=cleaned)

        # CHẤM THANG 0..4 (chấm ảnh ĐÃ dọn — phản ánh đúng đầu ra cuối)
        if self.judge is not None:
            report = self.judge.evaluate(scene, EditResult(image=img, prompt=context.prompt))
            result.judged = True
            result.score = report.score
            result.passed = report.passed
            result.scores = report.scores

        self.store.log({
            "event": "generate",
            "scene_type": context.scene_type,
            "features": context.features,
            "light_sources": context.light_sources,
            "cleaned": cleaned,
            "score": result.score,
            "passed": result.passed,
            "levels": {s.cid: s.level for s in result.scores},
            "prompt": context.prompt,
        })
        return result

    def recent_log(self, n: int = 20) -> list:
        import json
        if not self.store.runs_path.exists():
            return []
        lines = self.store.runs_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(x) for x in lines[-n:]]
