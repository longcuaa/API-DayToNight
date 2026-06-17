"""service/settings.py — giới hạn tầng HTTP, đọc từ env."""
from __future__ import annotations
from dataclasses import dataclass
import os


def _i(n, d):
    try: return int(os.environ.get(n, d))
    except ValueError: return d


@dataclass(frozen=True)
class ServiceSettings:
    max_upload_bytes: int = _i("NB_MAX_UPLOAD_BYTES", 10 * 1024 * 1024)
    max_dim: int = _i("NB_MAX_DIM", 2048)
    max_pixels: int = _i("NB_MAX_PIXELS", 50_000_000)


SERVICE = ServiceSettings()
