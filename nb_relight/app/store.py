"""
store.py — lưu PROMPT TỐT NHẤT theo loại cảnh + nhật ký, để "áp dụng cho lần sau".
JSON đơn giản, dễ soi, dễ đổi sang DB sau này.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import json


class Store:
    def __init__(self, root: str | Path = ".nb_store"):
        self.root = Path(root); self.root.mkdir(parents=True, exist_ok=True)
        self.library_path = self.root / "library.json"
        self.runs_path = self.root / "runs.jsonl"

    def load_library(self) -> dict[str, str]:
        if self.library_path.exists():
            return json.loads(self.library_path.read_text())
        return {}

    def get(self, scene_type: str | None) -> str | None:
        return self.load_library().get(scene_type) if scene_type else None

    def update_best(self, scene_type: str, prompt: str, score: float) -> None:
        lib = self.load_library(); lib[scene_type] = prompt
        self.library_path.write_text(json.dumps(lib, indent=2, ensure_ascii=False))
        self.log({"event": "best", "scene_type": scene_type, "score": score, "prompt": prompt})

    def log(self, record: dict) -> None:
        record = {"ts": datetime.now(timezone.utc).isoformat(), **record}
        with self.runs_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
