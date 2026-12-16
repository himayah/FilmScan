from __future__ import annotations

import cv2
import numpy as np

from filmscan.models.film_format import FilmFormatSpec


def warp_frame_to_rectangle(
    image_rgb: np.ndarray,
    quad: np.ndarray,
    format_spec: FilmFormatSpec,
    target_long_side_px: int = 2000,
) -> np.ndarray:
    """コマの四隅(左上,右上,右下,左下)を、判型のアスペクト比に合わせた長方形へ射影変換する。"""
    aspect_ratio = format_spec.aspect_ratio  # 長辺/短辺
    target_short = int(round(target_long_side_px / aspect_ratio))

    top_left, top_right, _bottom_right, bottom_left = quad
    width = np.linalg.norm(top_right - top_left)
    height = np.linalg.norm(bottom_left - top_left)

    if width >= height:
        out_width, out_height = target_long_side_px, target_short
    else:
        out_width, out_height = target_short, target_long_side_px

    dst = np.array(
        [[0, 0], [out_width - 1, 0], [out_width - 1, out_height - 1], [0, out_height - 1]],
        dtype=np.float32,
    )
    matrix = cv2.getPerspectiveTransform(quad.astype(np.float32), dst)
    return cv2.warpPerspective(image_rgb, matrix, (out_width, out_height))
