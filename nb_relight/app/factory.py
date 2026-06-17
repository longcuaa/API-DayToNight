"""
factory.py — chọn linh kiện THẬT (Gemini) hay MOCK cho TỪNG tầng.

Mỗi tầng theo công tắc riêng trong Settings (gemini_analyzer / gemini_judge /
gemini_banana). Nhờ vậy có thể: đọc ngữ cảnh + chấm điểm bằng Gemini thật (free tier)
trong khi gen ảnh vẫn mock (gen ảnh tốn tiền, bật sau).
"""
from __future__ import annotations
from .config import Settings, DEFAULT


def build_analyzer(settings: Settings = DEFAULT):
    """Tầng 1 — Context Analyzer (đọc ngữ cảnh)."""
    if settings.gemini_analyzer:
        from .context_analyzer import GeminiContextAnalyzer
        return GeminiContextAnalyzer(model=settings.models.vision, mood=settings.mood)
    from .context_analyzer import MockContextAnalyzer
    return MockContextAnalyzer(mood=settings.mood)


def build_banana(settings: Settings = DEFAULT):
    """Tầng 2 — Nano Banana (gen ảnh)."""
    if settings.gemini_banana:
        from .nano_banana import NanoBananaClient
        return NanoBananaClient(settings.models.banana)
    from .mocks.mock_banana import MockBanana
    return MockBanana()


def build_judge_optional(settings: Settings = DEFAULT):
    """Chấm điểm thang — KHÔNG lặp. Trả None nếu tắt."""
    if not settings.enable_judge:
        return None
    if settings.gemini_judge:
        from .judge import LLMJudge
        return LLMJudge(settings.models.vision)
    from .mocks.mock_judge import MockJudge
    return MockJudge()
