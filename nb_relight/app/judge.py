"""
judge.py — LLM-as-judge THẬT (Gemini có thị giác), chấm theo THANG 0..4.

Gửi ẢNH GỐC + ẢNH ĐẦU RA + danh sách tiêu chí cho Gemini trong MỘT lời gọi,
yêu cầu chấm mỗi tiêu chí 0..4 kèm lý do, trả JSON {cid: {level, reason}}.
CHỈ để báo cáo chất lượng & tinh chỉnh rule — KHÔNG dùng để lặp viết lại prompt.

Gửi cả ảnh gốc là cần thiết cho các tiêu chí so sánh (giữ cảnh, giữ chữ, nguồn sáng lạ).
"""
from __future__ import annotations
import json

from .schemas import ImageInput, EditResult, JudgeReport, CriterionScore
from .rubric import CRITERIA, MAX_LEVEL, score_levels, Criterion
from .imaging import to_pil
from .config import DEFAULT
from .genai_client import get_client


def _build_instruction(criteria: list[Criterion]) -> str:
    lines = [
        "Bạn là giám khảo chấm ảnh đã được chuyển từ ban ngày sang ban đêm và tắt đèn.",
        "Ảnh THỨ NHẤT là ảnh GỐC (ban ngày). Ảnh THỨ HAI là KẾT QUẢ cần chấm.",
        f"Chấm MỖI tiêu chí theo THANG ĐIỂM 0..{MAX_LEVEL} (0=rất tệ, {MAX_LEVEL}=hoàn hảo).",
        "Chấm KHẮT KHE: chỉ cho điểm cao khi đạt thật sự. Khi nghi ngờ, hạ điểm.",
        "Một đốm chói nhỏ, một phản chiếu mờ trên kính, một phòng nền còn sáng, một chữ bị méo -> đều phải bị trừ điểm mạnh.",
        "Chỉ trả về JSON hợp lệ, không thêm chữ nào khác, dạng:",
        '{"<cid>": {"level": <0..%d>, "reason": "..."}}' % MAX_LEVEL,
        "Các tiêu chí (cid: mô tả & ý nghĩa thang điểm):",
    ]
    for c in criteria:
        lines.append(f"- {c.cid}: {c.question}")
    return "\n".join(lines)


class LLMJudge:
    def __init__(self, model: str | None = None, criteria: list[Criterion] | None = None):
        self.model = model or DEFAULT.models.vision
        self.criteria = criteria or CRITERIA

    def evaluate(self, original: ImageInput, result: EditResult) -> JudgeReport:
        client = get_client()
        resp = client.models.generate_content(
            model=self.model,
            contents=[_build_instruction(self.criteria),
                      to_pil(original.image), to_pil(result.image)],
        )
        data = _parse_json(_text(resp))
        return build_report(data)


def build_report(levels: dict) -> JudgeReport:
    """Dùng chung cho judge thật và mock: levels = {cid: {level, reason}} hoặc {cid: int}."""
    scores: list[CriterionScore] = []
    for c in CRITERIA:
        item = levels.get(c.cid, {})
        if isinstance(item, dict):
            raw, reason = item.get("level", 0), str(item.get("reason", ""))
        else:
            raw, reason = item, ""
        try:
            lvl = int(round(float(raw)))
        except (TypeError, ValueError):
            lvl = 0
        lvl = max(0, min(MAX_LEVEL, lvl))
        scores.append(CriterionScore(cid=c.cid, question=c.question, level=lvl,
                                     max_level=MAX_LEVEL, hard_gate=c.hard_gate,
                                     min_pass=c.min_pass, reason=reason))
    score, passed = score_levels({s.cid: s.level for s in scores})
    return JudgeReport(score=score, passed=passed, scores=scores,
                       feedback=feedback_from(scores))


def feedback_from(scores) -> str:
    weak = [s for s in scores if s.level < s.max_level]
    if not weak:
        return "Đạt mức tối đa mọi tiêu chí."
    return "; ".join(f"{s.cid}={s.level}/{s.max_level}"
                     + (f" ({s.reason})" if s.reason else "") for s in weak)


def _text(resp) -> str:
    try:
        return resp.text or ""
    except Exception:
        out = []
        for c in getattr(resp, "candidates", []) or []:
            for p in getattr(c.content, "parts", []) or []:
                if getattr(p, "text", None):
                    out.append(p.text)
        return "".join(out)


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):]
    try:
        return json.loads(text[text.find("{"): text.rfind("}") + 1])
    except Exception:
        return {}
