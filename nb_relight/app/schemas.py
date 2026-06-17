"""schemas.py — hợp đồng dữ liệu giữa các stage."""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np


@dataclass
class ImageInput:
    image: np.ndarray            # (H,W,3) float [0,1]
    name: str = "scene"


@dataclass
class EditResult:
    image: np.ndarray            # ảnh Nano Banana trả về
    prompt: str                  # prompt đã dùng để sinh ra nó
    model: str = "nano-banana"


@dataclass
class CriterionScore:
    """Điểm THANG của một tiêu chí (0..max_level)."""
    cid: str
    question: str
    level: int                   # mức chấm 0..max_level
    max_level: int
    hard_gate: bool
    min_pass: int
    reason: str = ""

    @property
    def passed(self) -> bool:    # với gate: đạt nếu level >= min_pass
        return self.level >= self.min_pass


@dataclass
class JudgeReport:
    score: float                 # điểm tổng [0,1] (trung bình có trọng số)
    passed: bool                 # mọi gate cứng đạt mức tối thiểu
    scores: list[CriterionScore] = field(default_factory=list)
    feedback: str = ""           # mô tả ngắn các tiêu chí yếu (để log / dọn / tinh chỉnh)

    def failed(self) -> list[CriterionScore]:
        return [s for s in self.scores if s.hard_gate and not s.passed]

    def weak(self) -> list[CriterionScore]:
        return [s for s in self.scores if s.level < s.max_level]


@dataclass
class ContextReport:
    """Kết quả ĐỌC ngữ cảnh của Context Analyzer cho 1 ảnh."""
    scene_type: str
    light_sources: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    mood: str = "dusk"
    notes: str = ""
    prompt: str = ""


@dataclass
class GenerationResult:
    """Kết quả 1 lần xử lý ảnh (1 chiều, 1 lần gen): đọc ngữ cảnh -> lắp prompt -> gen -> dọn."""
    image: np.ndarray
    context: ContextReport
    prompt: str
    cleaned: list[str] = field(default_factory=list)   # các bước cleanup đã áp dụng
    score: float = 0.0
    passed: bool = False
    judged: bool = False
    scores: list = field(default_factory=list)         # list[CriterionScore]
