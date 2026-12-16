from __future__ import annotations

import numpy as np

from filmscan.core.perspective import warp_frame_to_rectangle
from filmscan.models.film_format import FilmFormat, get_format_spec


def test_warp_frame_to_rectangle_outputs_expected_aspect_ratio():
    spec = get_format_spec(FilmFormat.FORMAT_35MM)
    image = np.zeros((400, 600, 3), dtype=np.uint8)
    quad = np.array([[50, 50], [550, 60], [540, 350], [40, 340]], dtype=np.float32)

    result = warp_frame_to_rectangle(image, quad, spec, target_long_side_px=600)

    height, width = result.shape[:2]
    aspect = width / height if width >= height else height / width
    assert abs(aspect - spec.aspect_ratio) < 0.05
