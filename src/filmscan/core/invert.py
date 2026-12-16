from __future__ import annotations

import numpy as np

from filmscan.models.settings import FilmType, ProcessingSettings


def _auto_levels_per_channel(
    image: np.ndarray, shadow_clip_percent: float, highlight_clip_percent: float
) -> np.ndarray:
    """チャンネルごとにパーセンタイルクリップしてヒストグラムストレッチする。"""
    channels = image.astype(np.float32)
    lo = np.percentile(channels, shadow_clip_percent, axis=(0, 1))
    hi = np.percentile(channels, 100 - highlight_clip_percent, axis=(0, 1))
    hi = np.where(hi <= lo, lo + 1.0, hi)
    stretched = (channels - lo) / (hi - lo) * 255.0
    return np.clip(stretched, 0, 255).astype(np.uint8)


def invert_negative(image_rgb: np.ndarray, settings: ProcessingSettings) -> np.ndarray:
    """ネガをポジへ反転する。カラーネガはチャンネル別オートレベルでオレンジベースを除去する。"""
    inverted = np.clip(255 - image_rgb.astype(np.int16), 0, 255).astype(np.uint8)

    if settings.film_type == FilmType.BW_NEGATIVE:
        gray = inverted.mean(axis=2, keepdims=True).astype(np.uint8)
        gray_rgb = np.repeat(gray, 3, axis=2)
        return _auto_levels_per_channel(
            gray_rgb, settings.shadow_clip_percent, settings.highlight_clip_percent
        )

    if settings.auto_white_balance:
        inverted = _auto_levels_per_channel(
            inverted, settings.shadow_clip_percent, settings.highlight_clip_percent
        )
    return inverted
