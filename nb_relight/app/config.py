"""
config.py — toàn bộ tham số, đọc từ environment.

Có thể bật Gemini thật cho TỪNG tầng riêng (tiết kiệm free tier):
  - analyzer (đọc ngữ cảnh) + judge (chấm điểm): chạy trên gemini-2.5-flash (CÓ free tier)
  - banana (gen ảnh): KHÔNG có free tier -> để mock trước, bật sau khi sẵn sàng trả phí
"""
from __future__ import annotations
from dataclasses import dataclass, field
import os


def _load_dotenv() -> None:
    """Nạp biến từ file .env (nếu có) vào os.environ — KHÔNG ghi đè biến đã đặt sẵn.
    Không cần thư viện ngoài. Tìm .env ở thư mục hiện tại và 2 cấp cha.
    Nhờ vậy đặt GEMINI_API_KEY / NB_* trong .env là tự có tác dụng."""
    from pathlib import Path
    candidates = [Path.cwd()] + list(Path.cwd().parents[:2])
    for base in candidates:
        f = base / ".env"
        if not f.is_file():
            continue
        try:
            for line in f.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k:
                    os.environ.setdefault(k, v)   # shell vẫn ưu tiên hơn .env
        except Exception:
            pass
        break


_load_dotenv()


def _master_gemini() -> bool:
    """Mặc định: dùng Gemini nếu NB_USE_GEMINI=1 hoặc có GEMINI_API_KEY."""
    return os.environ.get(
        "NB_USE_GEMINI", "1" if os.environ.get("GEMINI_API_KEY") else "0") == "1"


@dataclass(frozen=True)
class Models:
    # Nano Banana 2 (Gemini 3.1 Flash Image). Bản Pro: "gemini-3-pro-image-preview".
    banana: str = os.environ.get("NB_BANANA_MODEL", "gemini-3.1-flash-image-preview")
    # Model có thị giác cho ĐỌC ngữ cảnh + CHẤM điểm (có free tier).
    vision: str = os.environ.get("NB_VISION_MODEL", "gemini-2.5-flash")


@dataclass(frozen=True)
class Settings:
    models: Models = field(default_factory=Models)

    # Công tắc TỔNG. Mặc định: thật nếu có GEMINI_API_KEY, ngược lại mock.
    use_gemini: bool = field(default_factory=_master_gemini)

    # Công tắc TỪNG TẦNG. None = theo use_gemini. Đặt env để ghi đè riêng:
    #   NB_GEMINI_ANALYZER / NB_GEMINI_JUDGE / NB_GEMINI_BANANA = 0|1
    # Ví dụ tiết kiệm free tier: bật analyzer+judge thật, để banana mock:
    #   NB_USE_GEMINI=1  NB_GEMINI_BANANA=0
    gemini_analyzer: bool | None = None
    gemini_judge: bool | None = None
    gemini_banana: bool | None = None

    # mood CỐ ĐỊNH do dev đặt: 'dusk' (6h tối) | 'night' (đêm khuya).
    mood: str = os.environ.get("NB_MOOD", "dusk")

    # CHẤM điểm thang (0..4), nhiều tiêu chí + khắt khe. Chỉ báo cáo, KHÔNG lặp.
    enable_judge: bool = os.environ.get("NB_ENABLE_JUDGE", "1") == "1"
# DỌN ảnh bằng numpy (miễn phí) để đầu ra sạch hơn — chỉ chỉnh ánh sáng/màu.
    enable_cleanup: bool = os.environ.get("NB_ENABLE_CLEANUP", "1") == "1"
    cleanup_strength: float = float(os.environ.get("NB_CLEANUP_STRENGTH", "1.0"))

    store_dir: str = os.environ.get("NB_STORE_DIR", ".nb_store")

    def __post_init__(self):
        # Quyết định từng tầng: env override > tham số truyền vào > theo use_gemini.
        def resolve(attr: str, env_name: str, current):
            v = os.environ.get(env_name)
            if v is not None:
                object.__setattr__(self, attr, v == "1")
            elif current is None:
                object.__setattr__(self, attr, self.use_gemini)
        resolve("gemini_analyzer", "NB_GEMINI_ANALYZER", self.gemini_analyzer)
        resolve("gemini_judge",    "NB_GEMINI_JUDGE",    self.gemini_judge)
        resolve("gemini_banana",   "NB_GEMINI_BANANA",   self.gemini_banana)


DEFAULT = Settings()
