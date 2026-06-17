"""
rules.py — BỘ RULE bạn cài (trái tim của hệ thống).

Ý tưởng: rule thì CỐ ĐỊNH và dễ sửa; prompt thì THÍCH ỨNG theo ngữ cảnh từng ảnh.
Context Analyzer (VLM) chỉ ĐỌC ngữ cảnh (trả về cảnh + đặc điểm + nguồn sáng);
hàm build_prompt() ở đây LẮP prompt cuối cùng từ các mảnh rule tương ứng.

Bạn chỉnh hành vi hệ thống bằng cách sửa các chuỗi rule dưới đây — KHÔNG cần đụng code.

Cấu trúc:
  BASE_RULES      — luôn áp dụng cho MỌI ảnh (giữ cấu trúc, giữ chữ, tắt đèn...).
  SCENE_RULES     — thêm theo LOẠI CẢNH (office / bedroom / outdoor...).
  FEATURE_RULES   — thêm khi PHÁT HIỆN đặc điểm (vách kính, biển chữ, màn hình...).
  NEGATIVE_RULES  — các thứ cấm sinh ra, ghép ở cuối prompt.
"""
from __future__ import annotations


# ── 1. Rule nền — áp dụng cho mọi ảnh ────────────────────────────────────────
BASE_RULES = """Day-to-night conversion of the provided input image. Photorealistic, ultra-high-resolution. Edit ONLY the lighting and time of day; treat everything else as fixed.

STRUCTURE — preserve exactly: keep the exact spatial layout, geometry, composition, perspective, camera angle and focal length. Every object, wall, desk and fixture stays in its original position and shape. Do not add, remove, move or deform anything. Do not change the aspect ratio and do not crop.

LIGHTING — turn off ALL artificial light sources in the entire scene. Every lamp, bulb, LED panel and lit fixture must become completely unlit, dark and inactive."""


# ── 2. Rule theo loại cảnh ───────────────────────────────────────────────────
SCENE_RULES = {
    "office": (
        "SCENE: an indoor office. Plunge the whole workspace into clean dark shadow as if "
        "everyone left and switched the lights off at the end of the day."
    ),
    "bedroom": (
        "SCENE: a bedroom. Turn off all bedside and ceiling lamps. Only faint moonlight "
        "ambience remains; keep a calm, soft, dark night mood."
    ),
    "kitchen": (
        "SCENE: a kitchen. Turn off under-cabinet, ceiling and appliance lights. Surfaces "
        "fall into clean dark shadow."
    ),
    "outdoor": (
        "SCENE: an outdoor view. Set a deep blue night sky after sunset. Keep natural "
        "moonlight only; do not invent street lamps or building lights that are not present."
    ),
    "street": (
        "SCENE: a street. Night sky after sunset. Keep ONLY the light sources actually "
        "present in the input; do not add new street lamps, signs or window lights."
    ),
    "nature": (
        "SCENE: a nature/landscape view. Deep blue moonlit night sky, soft natural ambient "
        "only, no artificial lights."
    ),
    "indoor": (
        "SCENE: a generic indoor room. Turn off every interior light; keep clean dark shadow."
    ),
}
DEFAULT_SCENE = "indoor"


# ── 3. Rule theo đặc điểm phát hiện được ────────────────────────────────────
# Khi analyzer phát hiện đặc điểm nào -> ghép mảnh rule tương ứng vào prompt.
FEATURE_RULES = {
    "text_signs": (
        "TEXT (critical): keep ALL existing text, hanging signs, logos, labels and small "
        "typography pixel-identical to the input. Do not redraw, translate, restyle or "
        "invent any characters. Zero text changes."
    ),
    "glass_partitions": (
        "GLASS: erase all reflections, glare, hot spots and mirrored shapes of lights from "
        "every glass door, window and partition. Glass must read dark, clean and transparent."
    ),
    "background_rooms": (
        "BACKGROUND BLACKOUT (critical): the blackout applies to the distant background rooms "
        "behind partitions too. All far overhead LED panels must be completely unlit and dark. "
        "No illuminated room or glowing white panel may remain visible in the distance."
    ),
    "ceiling_led_panels": (
        "CEILING PANELS: every overhead white LED panel becomes dark grey/black and inactive, "
        "near and far."
    ),
    "screens_monitors": (
        "SCREENS: all monitors, TVs and device screens are powered off — dark, no glow."
    ),
    "windows": (
        "WINDOWS: exterior windows show a dark night sky after sunset; faint cool ambient only."
    ),
    "people": (
        "PEOPLE: keep any people in their exact pose and position; do not alter or remove them."
    ),
}


# ── 4. Tông màu / mood (theo độ tối mong muốn) ──────────────────────────────
MOOD_RULES = {
    "dusk":  "MOOD: 6 PM dusk. Dim, clean shadows lit only by fading twilight; deep but not pure-black tones, believable low-light color.",
    "night": "MOOD: late night. Deep, rich, near-total darkness with clean black tones and only very faint residual ambient.",
}
DEFAULT_MOOD = "dusk"


# ── 5. Rule phủ định — ghép cuối prompt ─────────────────────────────────────
NEGATIVE_RULES = (
    "NEGATIVE — strictly avoid generating: illuminated rooms, lit background, bright white "
    "ceiling panels in the distance, glowing lights behind glass, glass reflections, phantom "
    "or invented lights, daylight, text hallucination, gibberish or altered text, deformed or "
    "added objects, heavy film grain, camera noise."
)


def build_prompt(scene_type: str, features: list[str], mood: str = DEFAULT_MOOD) -> str:
    """LẮP prompt cuối cùng từ ngữ cảnh đã đọc được.

    scene_type : nhãn cảnh (office/bedroom/...) -> chọn SCENE_RULES
    features   : danh sách đặc điểm phát hiện được -> chọn FEATURE_RULES
    mood       : 'dusk' (6h tối) hoặc 'night' (đêm khuya)
    """
    parts = [BASE_RULES]
    parts.append(SCENE_RULES.get(scene_type, SCENE_RULES[DEFAULT_SCENE]))
    # ghép rule theo đúng thứ tự khai báo trong FEATURE_RULES (ổn định, dễ đọc)
    for key in FEATURE_RULES:
        if key in features:
            parts.append(FEATURE_RULES[key])
    parts.append(MOOD_RULES.get(mood, MOOD_RULES[DEFAULT_MOOD]))
    parts.append(NEGATIVE_RULES)
    return "\n\n".join(parts)
