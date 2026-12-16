from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from filmscan.models.film_format import FilmFormat


class FilmType(Enum):
    COLOR_NEGATIVE = "color_negative"
    BW_NEGATIVE = "bw_negative"


@dataclass
class ProcessingSettings:
    film_format: FilmFormat = FilmFormat.FORMAT_35MM
    film_type: FilmType = FilmType.COLOR_NEGATIVE

    # 一コマ検出
    min_frame_area_ratio: float = 0.02  # ストリップ幅に対する最小コマ幅の比率(誤検出除去用)

    # ネガ反転
    auto_white_balance: bool = True
    shadow_clip_percent: float = 0.5  # オートレベルのシャドウ側クリップ率(%)
    highlight_clip_percent: float = 0.5  # オートレベルのハイライト側クリップ率(%)

    output_dir: Path | None = None
    output_format: str = "tiff"  # "tiff" | "png" | "jpeg"
    output_quality: int = 95  # jpeg書き出し時の品質
