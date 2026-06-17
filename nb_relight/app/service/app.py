"""
service/app.py — HTTP API (luồng đọc-ngữ-cảnh → lắp-prompt → gen).

  POST /v1/relight   multipart: file=<image> [format=image|json]  (CHỈ cần file)
  GET  /healthz
  GET  /v1/recent    xem ngữ cảnh + prompt các lần gần nhất
  GET  /             trang chủ

Người dùng CHỈ upload ảnh. Hệ thống tự đọc ngữ cảnh và tự lắp prompt phù hợp.
"""
from __future__ import annotations
from contextlib import asynccontextmanager
import base64

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Response, Request
from fastapi.responses import JSONResponse, HTMLResponse
from PIL import Image

from ..pipeline import Pipeline
from ..config import DEFAULT
from .. import imaging
from .settings import SERVICE


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pipeline = Pipeline(DEFAULT)
    yield


app = FastAPI(title="Nano Banana Relight API", version="2.0.0",
              description="Đọc ngữ cảnh từng ảnh → lắp prompt theo rule → gen ảnh đêm.",
              lifespan=lifespan)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def root():
    return """<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8">
<title>Nano Banana Relight API</title>
<style>body{font-family:sans-serif;background:#f0f0f0;min-height:100vh;display:flex;
flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:24px}
h1{font-size:1.5rem}.sub{color:#666;text-align:center;max-width:440px;line-height:1.5}
.cards{display:flex;gap:14px;flex-wrap:wrap;justify-content:center;margin-top:10px}
.card{display:flex;flex-direction:column;align-items:center;justify-content:center;
width:150px;height:104px;border-radius:14px;text-decoration:none;font-weight:500;gap:8px;
box-shadow:0 2px 10px rgba(0,0,0,.1);transition:.15s}.card:hover{transform:translateY(-4px)}
.icon{font-size:2rem}.d{background:#6c63ff;color:#fff}.h{background:#1d9e75;color:#fff}
.r{background:#ba7517;color:#fff}</style></head><body>
<div style="font-size:3rem">🍌</div><h1>Nano Banana Relight API</h1>
<p class="sub">Upload ảnh ban ngày → hệ thống tự đọc ngữ cảnh và lắp prompt phù hợp →
trả ảnh ban đêm đã tắt đèn. Bạn không cần nhập prompt.</p>
<div class="cards">
<a class="card d" href="/docs"><span class="icon">📖</span>Swagger Docs</a>
<a class="card h" href="/healthz"><span class="icon">✅</span>Health</a>
<a class="card r" href="/v1/recent"><span class="icon">🧠</span>Ngữ cảnh gần đây</a>
</div></body></html>"""


def _decode(data: bytes):
    if len(data) > SERVICE.max_upload_bytes:
        raise HTTPException(413, "Ảnh upload quá lớn")
    Image.MAX_IMAGE_PIXELS = SERVICE.max_pixels
    try:
        img = imaging.load_from_bytes(data)
    except Exception as e:
        raise HTTPException(415, f"Không decode được ảnh: {e}")
    h, w = img.shape[:2]
    if max(h, w) > SERVICE.max_dim:
        import numpy as np
        s = SERVICE.max_dim / max(h, w)
        pil = imaging.to_pil(img).resize((max(1, int(w*s)), max(1, int(h*s))), Image.LANCZOS)
        img = np.asarray(pil, "float32") / 255.0
    return img


@app.get("/healthz")
def healthz(request: Request):
    p: Pipeline = request.app.state.pipeline
    st = p.settings
    return {"status": "ok",
            "analyzer": "gemini" if st.gemini_analyzer else "mock",
            "judge": ("gemini" if st.gemini_judge else "mock") if p.judge else "off",
            "banana": "gemini" if st.gemini_banana else "mock",
            "vision_model": st.models.vision,
            "banana_model": st.models.banana,
            "mood": st.mood}


@app.get("/v1/recent", summary="Ngữ cảnh + prompt các lần xử lý gần nhất")
def recent(request: Request, n: int = 20):
    return request.app.state.pipeline.recent_log(n)


@app.post("/v1/relight", summary="Đọc ngữ cảnh ảnh → lắp prompt → gen ảnh đêm")
def relight(request: Request,
            file: UploadFile = File(..., description="Ảnh đầu vào (PNG/JPG). CHỈ cần ảnh."),
            format: str = Form("image", description="'image' (PNG) hoặc 'json'")):
    # Người dùng chỉ upload ảnh — không chọn mood/scene. mood do dev đặt trong config.
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(415, f"Content-type không phải ảnh: {file.content_type}")

    img = _decode(file.file.read())
    pipe: Pipeline = request.app.state.pipeline
    res = pipe.relight(img)

    ctx = res.context
    headers = {
        "X-NB-Scene-Type": ctx.scene_type,
        "X-NB-Features": ",".join(ctx.features) if ctx.features else "none",
        "X-NB-Score": f"{res.score:.3f}",
        "X-NB-Pass": "true" if res.passed else "false",
        "X-NB-Mood": ctx.mood,
        "X-NB-Cleaned": ",".join(res.cleaned) if res.cleaned else "none",
    }

    if format == "json":
        return JSONResponse({
            "context": {
                "scene_type": ctx.scene_type,
                "light_sources": ctx.light_sources,
                "features": ctx.features,
                "mood": ctx.mood,
                "notes": ctx.notes,
            },
            "prompt_used": res.prompt,          # prompt đã LẮP theo ngữ cảnh
            "cleanup_applied": res.cleaned,     # các bước dọn ảnh đã chạy
            "judged": res.judged,
            "score": round(res.score, 4),       # điểm tổng 0..1 (trung bình có trọng số)
            "passed": res.passed,               # mọi gate cứng đạt mức tối thiểu
            "scores": [{"cid": s.cid, "level": s.level, "max": s.max_level,
                        "gate": s.hard_gate, "passed": s.passed, "reason": s.reason}
                       for s in res.scores],
            "image_base64": base64.b64encode(imaging.to_png_bytes(res.image)).decode(),
        }, headers=headers)

    return Response(content=imaging.to_png_bytes(res.image),
                    media_type="image/png", headers=headers)
