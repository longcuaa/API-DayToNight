"""
nano_banana.py — client gọi API Nano Banana (Gemini image) để CHỈNH ảnh.

Vào: ảnh gốc + prompt.  Ra: ảnh đã chỉnh (ngày -> đêm, tắt đèn).
Đây là bước "gửi về API Nano Banana" trong luồng của bạn.

Lưu ý: ảnh Nano Banana sinh ra có watermark SynthID (theo tài liệu Gemini).
"""
from __future__ import annotations
import io
import numpy as np

from .schemas import ImageInput, EditResult
from .imaging import to_pil
from .config import Models, DEFAULT
from .genai_client import get_client


class NanoBananaClient:
    def __init__(self, model: str | None = None):
        self.model = model or DEFAULT.models.banana

    def edit(self, scene: ImageInput, prompt: str) -> EditResult:
        client = get_client()
        pil = to_pil(scene.image)
        # SDK google-genai chấp nhận PIL.Image trực tiếp trong contents
        resp = client.models.generate_content(
            model=self.model,
            contents=[prompt, pil],
        )
        out = _first_image(resp)
        if out is None:
            raise RuntimeError("Nano Banana không trả về ảnh (chỉ có text/không có ảnh).")
        arr = np.asarray(out.convert("RGB"), np.float32) / 255.0
        return EditResult(image=arr, prompt=prompt, model=self.model)


def _first_image(resp):
    """Lấy ảnh đầu tiên từ response google-genai."""
    from PIL import Image
    for cand in getattr(resp, "candidates", []) or []:
        for part in getattr(cand.content, "parts", []) or []:
            inline = getattr(part, "inline_data", None)
            if inline is not None and getattr(inline, "data", None):
                return Image.open(io.BytesIO(inline.data))
    return None
