# Nano Banana Relight API

Service: **POST một ảnh ban ngày → nhận lại ảnh ban đêm đã tắt hết đèn.**

Người dùng cuối **chỉ cần upload ảnh** — không nhập prompt, không chọn cảnh, không
chọn tông tối. Hệ thống tự đọc ngữ cảnh, lắp prompt, gen 1 ảnh, dọn cho sạch, rồi chấm điểm.

## Kiến trúc: 1 chiều, GEN ĐÚNG 1 LẦN

```
Ảnh vào
  ├─ [Tầng 1] Context Analyzer (VLM + BỘ RULE) → đọc cảnh/nguồn sáng/đặc điểm
  ├─ rules.build_prompt → LẮP prompt RIÊNG cho ngữ cảnh đó
  ├─ [Tầng 2] Nano Banana → GEN 1 ảnh (full resolution, KHÔNG giảm chất lượng)
  ├─ cleanup → DỌN ánh sáng/màu bằng numpy (miễn phí) cho sạch hơn
  └─ (tùy chọn) LLM-judge → CHẤM THANG 0..4 nhiều tiêu chí (báo cáo, KHÔNG lặp)
       → trả ảnh
```

- **Chỉ gen 1 ảnh.** Không best-of-N, không lặp viết lại prompt.
- **"Sạch hơn"** đến từ (a) bộ rule tốt và (b) bước **cleanup photometric** — không phải gen nhiều lần.
- **Chấm khắt khe** chỉ là báo cáo/đánh giá chất lượng; nó không tốn thêm tiền gen ảnh.

## Chạy nhanh (mock, không cần API key)

```bash
pip install -e ".[api,dev]"
python run_demo.py                          # in bảng điểm thang 0..4 + cleanup
python try_contexts.py                      # thử 3 ngữ cảnh khác nhau
pytest                                      # 25 test
uvicorn app.service.app:app --port 8000     # trang chủ: /  ·  docs: /docs
```

```bash
curl -F "file=@day.png" http://localhost:8000/v1/relight -o night.png
```

## Chạy thật với Gemini / Nano Banana

```bash
pip install -e ".[api,gemini]"
export GEMINI_API_KEY=...                   # https://aistudio.google.com
export NB_USE_GEMINI=1
uvicorn app.service.app:app --port 8000
```

## Bật Gemini cho từng tầng (tận dụng free tier)

`gemini-2.5-flash` (đọc ngữ cảnh + chấm điểm) **có free tier**; gen ảnh thì **không**.
Nên giai đoạn thử: bật analyzer + judge thật, để gen ảnh mock.

```bash
pip install -e ".[api,gemini]"
export GEMINI_API_KEY=...        # https://aistudio.google.com
set NB_USE_GEMINI=1              # Windows: set · Mac/Linux: export
set NB_GEMINI_BANANA=0          # gen ảnh vẫn mock -> KHÔNG tốn tiền
uvicorn app.service.app:app --port 8000
```

`GET /healthz` cho biết mỗi tầng đang chạy gì:
```json
{"analyzer":"gemini","judge":"gemini","banana":"mock"}
```

| Công tắc | Mặc định | |
|----------|----------|--|
| `NB_USE_GEMINI` | `0` | công tắc tổng (có `GEMINI_API_KEY` -> tự `1`) |
| `NB_GEMINI_ANALYZER` | theo tổng | đọc ngữ cảnh bằng Gemini |
| `NB_GEMINI_JUDGE` | theo tổng | chấm điểm bằng Gemini |
| `NB_GEMINI_BANANA` | theo tổng | gen ảnh bằng Gemini (tốn tiền) |

Khi gen ảnh còn mock, ảnh trả về là ảnh làm-tối tất định (không phải ảnh đêm thật) —
nhưng KIỂM TRA được analyzer đọc ngữ cảnh đúng chưa và judge chấm hợp lý chưa.

## mood là CỐ ĐỊNH do dev đặt (không phải người dùng chọn)

| `NB_MOOD` | Ý nghĩa |
|-----------|---------|
| `dusk` (mặc định) | 6 giờ tối — tối nhưng còn ánh sáng nền nhẹ |
| `night` | đêm khuya — tối sâu hơn, gần như đen |

## Chấm điểm THANG (0..4), nhiều tiêu chí, khắt khe

Thay vì yes/no, mỗi tiêu chí chấm theo thang **0..4** (0=rất tệ, 4=hoàn hảo). Điểm tổng
là trung bình có trọng số (0..1). 6 tiêu chí là **gate cứng** — phải đạt mức tối thiểu,
nếu không thì cả ảnh FAIL dù điểm cao. Sửa trong `app/rubric.py`.

| Tiêu chí | Gate | Mức tối thiểu |
|----------|:----:|:-------------:|
| lights_off (tắt hết đèn) | ✓ | **4/4** |
| no_glare (sạch chói) | ✓ | 3/4 |
| no_reflections (sạch phản chiếu kính) | ✓ | 3/4 |
| no_foreign_light (không nguồn sáng lạ) | ✓ | **4/4** |
| structure_kept (giữ bố cục) | ✓ | 3/4 |
| text_preserved (giữ chữ) | ✓ | 3/4 |
| night_plausible · deep_shadows · color_natural · objects_visible | — | tính điểm |

## Cleanup — đầu ra sạch hơn mà vẫn 1 ảnh, không giảm chất lượng

`app/cleanup.py` dọn ảnh bằng numpy (miễn phí, không gọi model), chỉ chỉnh **ánh sáng & màu**,
KHÔNG đụng cấu trúc/độ phân giải. Mỗi bước chỉ chạy khi phát hiện lỗi:
1. **Nén ánh sáng dư** — kéo đèn còn sót / chói xuống.
2. **Khử ám màu lạ** — bớt cyan/tím về tông đêm tự nhiên.
3. **Làm sâu bóng tối** — đưa vùng tối nhất về đen sạch.

Chỉnh bằng `NB_ENABLE_CLEANUP` (0/1) và `NB_CLEANUP_STRENGTH` (0..2).

> Lưu ý: cleanup KHÔNG sửa được lỗi **cấu trúc** hay **chữ bị méo** do model gen — những lỗi
> đó cần rule/prompt tốt hơn, hoặc ghép ảnh (composite). Cleanup chỉ dọn ánh sáng & màu.

## API

| Method | Path | Mô tả |
|--------|------|-------|
| POST | `/v1/relight` | multipart: `file` (bắt buộc), `format=image\|json` |
| GET | `/healthz` | trạng thái + model + mood |
| GET | `/v1/recent?n=20` | ngữ cảnh + prompt + điểm các lần gần nhất |
| GET | `/` | trang chủ |

`format=json` trả về: `context`, `prompt_used`, `cleanup_applied`, `score` (0..1),
`passed`, `scores` (mỗi tiêu chí: `level`/`max`/`gate`/`passed`/`reason`), `image_base64`.
Header ảnh: `X-NB-Scene-Type`, `X-NB-Features`, `X-NB-Score`, `X-NB-Pass`, `X-NB-Mood`, `X-NB-Cleaned`.

## Chi phí

1 request ≈ **97% là tiền GEN ẢNH** ($0.067/ảnh 1024px). Đọc ngữ cảnh + chấm điểm (trên
`gemini-2.5-flash`) chỉ ~1.7%. **Chấm khắt khe KHÔNG tốn thêm token** (chỉ đổi ngưỡng).
Cleanup **miễn phí** (numpy). Vì luôn chỉ gen 1 ảnh nên không có gì bị nhân lên.

Cắt chi phí gen ảnh (phần đắt thật):

| Cấu hình | Chi phí/ảnh |
|----------|-------------|
| 1024px + chấm mọi ảnh | ~$0.069 |
| 1024px, tắt chấm (`NB_ENABLE_JUDGE=0`) | ~$0.067 |
| 512px (gen nhỏ hơn) | ~$0.045 |
| 1024px **Batch API** (chờ ≤24h) | ~$0.034 |

Mẹo: dùng `NB_VISION_MODEL=gemini-2.5-flash-lite` để đọc ngữ cảnh + chấm rẻ hơn ~3×. Bật
judge khi **tinh chỉnh rule**, tắt khi chạy thật (cleanup vẫn chạy, vẫn sạch).

## Biến môi trường

| Biến | Mặc định | |
|------|----------|--|
| `NB_USE_GEMINI` | `0` | `1` = dùng Gemini thật |
| `GEMINI_API_KEY` | — | key Gemini |
| `NB_BANANA_MODEL` | `gemini-3.1-flash-image-preview` | model gen ảnh |
| `NB_VISION_MODEL` | `gemini-2.5-flash` | model đọc ngữ cảnh + chấm |
| `NB_MOOD` | `dusk` | `dusk` / `night` |
| `NB_ENABLE_JUDGE` | `1` | `0` = tắt chấm điểm |
| `NB_ENABLE_CLEANUP` | `1` | `0` = tắt dọn ảnh |
| `NB_CLEANUP_STRENGTH` | `1.0` | mức dọn (0..2) |
| `NB_STORE_DIR` | `.nb_store` | thư mục log |
| `NB_MAX_DIM` | `2048` | cạnh dài tối đa (chỉ downscale ảnh QUÁ lớn, không phải giảm chất lượng đầu ra) |

## Cây thư mục

```
nb_relight/
├── README.md · docs/flow.md
├── pyproject.toml · requirements.txt · .env.example · .gitignore · run_demo.py · try_contexts.py · conftest.py
├── app/
│   ├── config.py            tham số (NB_MOOD, NB_ENABLE_JUDGE, NB_ENABLE_CLEANUP...)
│   ├── schemas.py           ImageInput · ContextReport · GenerationResult · CriterionScore · JudgeReport
│   ├── rules.py             ⭐ BỘ RULE bạn cài (base/scene/feature/mood/negative)
│   ├── context_analyzer.py  ⭐ TẦNG 1: VLM đọc ngữ cảnh (Gemini + mock)
│   ├── nano_banana.py        TẦNG 2: gen ảnh (Gemini image)
│   ├── cleanup.py           ⭐ DỌN ảnh bằng numpy (nén sáng dư / khử ám màu / làm sâu bóng tối)
│   ├── rubric.py            ⭐ tiêu chí CHẤM THANG 0..4, nhiều chiều, khắt khe
│   ├── judge.py             chấm thang bằng Gemini (tùy chọn)
│   ├── pipeline.py           orchestrator: đọc ngữ cảnh → lắp prompt → gen → cleanup → chấm
│   ├── factory.py · store.py · imaging.py · metrics.py · synth.py · genai_client.py · demo.py
│   ├── mocks/                mock_banana · mock_judge (chạy offline)
│   └── service/              settings.py · app.py (FastAPI)
└── tests/  test_context.py · test_judge.py · test_cleanup.py · test_api.py
```

## So với phiên bản trước

- Bỏ best-of-N và `NB_NUM_CANDIDATES`, `NB_JUDGE_SAMPLE` → **luôn gen đúng 1 ảnh**.
- Rubric chuyển từ yes/no sang **thang 0..4, 10 tiêu chí, 6 gate cứng** (khắt khe hơn).
- Thêm **cleanup** (numpy, miễn phí) để đầu ra sạch hơn mà không gen lại, không giảm chất lượng.
