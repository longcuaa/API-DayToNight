# Luồng xử lý (1 chiều, gen đúng 1 lần)

```
client ──(ảnh)──► service/app.py  (validate, decode, downscale nếu > NB_MAX_DIM)
                      ▼
                 pipeline.relight(image)
                      │
   TẦNG 1 ── context_analyzer.analyze(ảnh)
            • Gemini vision / mock → scene_type, light_sources, features
            • rules.build_prompt(scene_type, features, mood)  (mood CỐ ĐỊNH)
              ghép BASE + SCENE + FEATURE + MOOD + NEGATIVE → prompt RIÊNG cho ảnh
                      ▼
   TẦNG 2 ── nano_banana.edit(ảnh, prompt) → GEN ĐÚNG 1 ẢNH (full resolution)
                      ▼
   CLEANUP ─ cleanup.clean(ảnh)  (numpy, MIỄN PHÍ, chỉ chỉnh ánh sáng/màu)
            1) nén ánh sáng dư  2) khử ám màu lạ  3) làm sâu bóng tối
            → ảnh SẠCH HƠN, cấu trúc & độ phân giải giữ nguyên
                      ▼
   CHẤM ──── judge.evaluate(ảnh gốc, ảnh đã dọn)  (tùy chọn, KHÔNG lặp)
            chấm THANG 0..4 cho 10 tiêu chí (6 gate cứng) → score 0..1 + pass
                      ▼
            store.log(...) → trả ảnh (hoặc JSON: context + prompt + cleanup + scores + base64)
```

## Vì sao chỉ gen 1 lần mà đầu ra vẫn sạch hơn

Hai đòn bẩy KHÔNG cần gen lại:
1. **Rule tốt** → prompt đúng ngữ cảnh → ảnh gen ra đã sạch sẵn.
2. **Cleanup photometric** → dọn nốt lỗi ánh sáng/màu còn sót (đèn dư, ám cyan, xám đục).

Chấm điểm (dù khắt khe) chỉ ĐO chất lượng — nó không sửa ảnh. Muốn ảnh sạch hơn nữa:
sửa `rules.py` (prompt) hoặc tăng `NB_CLEANUP_STRENGTH`. KHÔNG dùng best-of-N (tốn tiền gen).

## Giới hạn của cleanup

| Loại lỗi | Cleanup xử lý được? |
|----------|:-------------------:|
| Đèn còn sáng sót, đốm chói | ✓ (nén sáng) |
| Ám màu cyan/tím | ✓ (khử ám màu) |
| Vùng tối bị xám đục | ✓ (làm sâu bóng tối) |
| Chữ/biển bị méo do model gen | ✗ → cần rule tốt hơn hoặc ghép ảnh |
| Cấu trúc/đồ vật bị đổi | ✗ → cần rule tốt hơn |

## Trách nhiệm từng tầng

| Thành phần | Làm gì |
|------------|--------|
| `context_analyzer` | đọc ngữ cảnh từ ảnh |
| `rules` | lắp prompt từ ngữ cảnh (bạn kiểm soát) |
| `nano_banana` | gen 1 ảnh từ prompt |
| `cleanup` | dọn ánh sáng/màu (miễn phí) |
| `rubric` + `judge` | chấm thang 0..4 (đánh giá, không sửa) |
| `pipeline` | nối các tầng + log |
