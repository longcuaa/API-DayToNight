"""
context_analyzer.py — TẦNG 1: đọc ngữ cảnh từng ảnh.

Nhiệm vụ DUY NHẤT: nhìn ảnh và trả về ContextReport (cảnh gì, nguồn sáng nào,
đặc điểm gì, mood). KHÔNG tự viết prompt tự do — prompt được LẮP từ rules.py để
bạn kiểm soát hoàn toàn. Đây là điểm khác cốt lõi: AI đọc ngữ cảnh, RULE sinh prompt.

  GeminiContextAnalyzer : VLM Gemini đọc ảnh, trả JSON ngữ cảnh.
  MockContextAnalyzer   : suy luận bằng numpy (offline, không cần API key).
"""
from __future__ import annotations
import json
import numpy as np

from .schemas import ImageInput, ContextReport
from . import rules
from . import metrics as M


# Danh sách đặc điểm hợp lệ (phải khớp key trong rules.FEATURE_RULES)
VALID_FEATURES = list(rules.FEATURE_RULES.keys())
VALID_SCENES = list(rules.SCENE_RULES.keys())


# ── Analyzer thật (Gemini vision) ────────────────────────────────────────────
_INSTRUCTION = (
    "Bạn là bộ phân tích ngữ cảnh ảnh cho tác vụ chuyển ngày->đêm và tắt đèn.\n"
    "Nhìn ảnh và TRẢ VỀ DUY NHẤT JSON hợp lệ, không thêm chữ nào khác:\n"
    '{\n'
    '  "scene_type": một trong ' + str(VALID_SCENES) + ',\n'
    '  "light_sources": [danh sách nguồn sáng nhìn thấy, ví dụ "đèn LED trần","màn hình","cửa sổ"],\n'
    '  "features": [các đặc điểm có trong ảnh, chỉ chọn từ ' + str(VALID_FEATURES) + '],\n'
    '  "notes": "mô tả ngắn 1 câu"\n'
    '}\n'
    "Quy tắc chọn features:\n"
    "- text_signs: có biển/chữ/logo trong ảnh\n"
    "- glass_partitions: có vách/cửa kính\n"
    "- background_rooms: có phòng ở xa phía sau (sau vách kính)\n"
    "- ceiling_led_panels: có tấm đèn LED trần\n"
    "- screens_monitors: có màn hình/TV\n"
    "- windows: có cửa sổ ra ngoài trời\n"
    "- people: có người trong ảnh"
)


class GeminiContextAnalyzer:
    def __init__(self, model: str = "gemini-2.5-flash", mood: str = rules.DEFAULT_MOOD):
        self.model = model
        self.mood = mood

    def analyze(self, scene: ImageInput) -> ContextReport:
        from .genai_client import get_client
        from .imaging import to_pil
        try:
            client = get_client()
            resp = client.models.generate_content(
                model=self.model, contents=[_INSTRUCTION, to_pil(scene.image)])
            data = _parse_json(getattr(resp, "text", "") or "")
        except Exception:
            data = {}
        return _to_report(data, self.mood)


# ── Analyzer mock (heuristic numpy, offline) ────────────────────────────────
class MockContextAnalyzer:
    """Suy luận ngữ cảnh thô bằng màu + độ sáng. Đủ để test luồng; không chính
    xác như Gemini. (Mock không 'nhìn' được biển chữ hay vách kính nên giả định
    một bộ đặc điểm hợp lý cho cảnh trong nhà.)"""

    def __init__(self, mood: str = rules.DEFAULT_MOOD):
        self.mood = mood

    def analyze(self, scene: ImageInput) -> ContextReport:
        img = scene.image
        r, g, b = (float(img[..., i].mean()) for i in range(3))
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        hot = M.hot_fraction(img, 0.80)

        # đoán loại cảnh từ màu/sáng (thô)
        if g > r + 0.05 and luma > 0.35:
            scene_type = "outdoor"
        elif r > b + 0.05 and luma < 0.40:
            scene_type = "bedroom"
        else:
            scene_type = "indoor"

        # đoán đặc điểm: nếu có vùng sáng -> coi như có đèn trần + màn hình
        features = []
        if hot > 0.002:
            features += ["ceiling_led_panels", "screens_monitors"]
        if scene_type in ("indoor", "bedroom"):
            features += ["text_signs", "glass_partitions", "windows"]
        features = [f for f in dict.fromkeys(features) if f in VALID_FEATURES]

        light_sources = []
        if "ceiling_led_panels" in features: light_sources.append("đèn LED trần")
        if "screens_monitors" in features:   light_sources.append("màn hình")
        if "windows" in features:            light_sources.append("ánh sáng cửa sổ")

        return _to_report({
            "scene_type": scene_type,
            "light_sources": light_sources,
            "features": features,
            "notes": f"(mock) luma={luma:.2f}, hot={hot:.3f}",
        }, self.mood)


# ── helpers ──────────────────────────────────────────────────────────────────
def _to_report(data: dict, mood: str) -> ContextReport:
    scene = data.get("scene_type", rules.DEFAULT_SCENE)
    if scene not in VALID_SCENES:
        scene = rules.DEFAULT_SCENE
    features = [f for f in data.get("features", []) if f in VALID_FEATURES]
    light_sources = list(data.get("light_sources", []))
    notes = str(data.get("notes", ""))
    # LẮP prompt từ rule theo ngữ cảnh đã đọc
    prompt = rules.build_prompt(scene, features, mood=mood)
    return ContextReport(scene_type=scene, light_sources=light_sources,
                         features=features, mood=mood, notes=notes, prompt=prompt)


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):]
    try:
        return json.loads(text[text.find("{"): text.rfind("}") + 1])
    except Exception:
        return {}
