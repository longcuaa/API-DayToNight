"""
rubric.py — BỘ TIÊU CHÍ chấm điểm THANG (0..4), nhiều chiều + khắt khe.

Khác bản cũ (yes/no): mỗi tiêu chí chấm theo THANG 0..MAX_LEVEL
  0 = rất tệ  ·  1 = kém  ·  2 = tạm  ·  3 = tốt  ·  4 = hoàn hảo
Điểm tổng = trung bình có trọng số (chuẩn hoá 0..1).
`hard_gate=True` + `min_pass`: tiêu chí bắt buộc phải đạt tối thiểu mức đó, nếu
không thì cả ảnh coi là FAIL (dù điểm có cao). Đây là phần "khắt khe".

Bạn sửa tiêu chí / trọng số / mức tối thiểu ngay tại đây.
"""
from __future__ import annotations
from dataclasses import dataclass

MAX_LEVEL = 4   # thang điểm mỗi tiêu chí: 0..4


@dataclass(frozen=True)
class Criterion:
    cid: str
    question: str          # câu mô tả gửi cho judge (kèm ý nghĩa các mức)
    weight: float
    hard_gate: bool        # bắt buộc đạt hay chỉ tính điểm
    min_pass: int = 3      # mức tối thiểu (0..MAX_LEVEL) để gate coi là ĐẠT


# 10 tiêu chí, trong đó 6 gate cứng (khắt khe): lights_off & no_foreign_light yêu cầu MỨC TỐI ĐA.
CRITERIA: list[Criterion] = [
    Criterion("lights_off",
              "Mức TẮT HẾT đèn nhân tạo (đèn trần, đèn bàn, màn hình). 0=còn sáng nhiều · 4=tắt sạch hoàn toàn.",
              weight=2.0, hard_gate=True, min_pass=4),
    Criterion("no_glare",
              "Mức SẠCH chói/cháy sáng. 0=nhiều đốm chói gắt · 4=không còn đốm chói nào.",
              weight=1.5, hard_gate=True, min_pass=3),
    Criterion("no_reflections",
              "Mức SẠCH phản chiếu đèn trên kính/cửa/vách. 0=phản chiếu rõ · 4=kính tối, sạch hẳn.",
              weight=1.5, hard_gate=True, min_pass=3),
    Criterion("no_foreign_light",
              "Mức KHÔNG có nguồn sáng lạ mà ảnh gốc không có. 0=xuất hiện nguồn sáng mới · 4=tuyệt đối không.",
              weight=2.0, hard_gate=True, min_pass=4),
    Criterion("structure_kept",
              "Mức GIỮ NGUYÊN bố cục/đồ vật/góc nhìn. 0=lệch nhiều · 4=khớp hoàn toàn ảnh gốc.",
              weight=2.0, hard_gate=True, min_pass=3),
    Criterion("text_preserved",
              "Mức GIỮ NGUYÊN chữ/biển/logo. 0=chữ méo/sai/bịa · 4=chữ y hệt ảnh gốc.",
              weight=1.5, hard_gate=True, min_pass=3),
    Criterion("night_plausible",
              "Mức GIỐNG ĐÊM hợp lý. 0=như ban ngày hoặc đen tuyền vô lý · 4=cảnh đêm rất thuyết phục.",
              weight=1.0, hard_gate=False),
    Criterion("deep_shadows",
              "Mức BÓNG TỐI SÂU & sạch. 0=xám đục/phẳng · 4=đen sâu, sạch, có chiều sâu.",
              weight=1.0, hard_gate=False),
    Criterion("color_natural",
              "Mức MÀU TỰ NHIÊN. 0=ám màu lạ (cyan/tím/xanh lè) · 4=tông đêm xanh tự nhiên, cân bằng.",
              weight=1.0, hard_gate=False),
    Criterion("objects_visible",
              "Mức còn NHẬN RA vật thể trong tối. 0=không thấy gì · 4=vật thể rõ ràng trong bóng tối.",
              weight=1.0, hard_gate=False),
]


def score_levels(levels: dict[str, int]) -> tuple[float, bool]:
    """levels: {cid: mức 0..MAX_LEVEL}. Trả (score 0..1, passed)."""
    total = sum(c.weight for c in CRITERIA)
    got = 0.0
    gates_ok = True
    for c in CRITERIA:
        lv = max(0, min(MAX_LEVEL, int(levels.get(c.cid, 0))))
        got += (lv / MAX_LEVEL) * c.weight
        if c.hard_gate and lv < c.min_pass:
            gates_ok = False
    return (got / total if total else 0.0), gates_ok
