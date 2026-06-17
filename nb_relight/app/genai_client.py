"""
genai_client.py — tạo client google-genai một lần, import lười.
Chỉ cần khi dùng Gemini thật; test/mock không chạm vào đây.
"""
from __future__ import annotations
import functools


@functools.lru_cache(maxsize=1)
def get_client():
    try:
        from google import genai  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise ImportError(
            "Cần cài 'google-genai' để dùng Gemini/Nano Banana thật: "
            "pip install google-genai. (Đặt GEMINI_API_KEY trong môi trường.)"
        ) from e
    # genai.Client() tự đọc GEMINI_API_KEY từ env
    return genai.Client()
