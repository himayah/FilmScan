from __future__ import annotations

import numpy as np

from filmscan.core.invert import invert_negative
from filmscan.models.settings import FilmType, ProcessingSettings


def test_invert_negative_flips_brightness_for_color():
    settings = ProcessingSettings(film_type=FilmType.COLOR_NEGATIVE, auto_white_balance=False)
    dark = np.full((10, 10, 3), 30, dtype=np.uint8)
    bright = np.full((10, 10, 3), 220, dtype=np.uint8)

    dark_result = invert_negative(dark, settings)
    bright_result = invert_negative(bright, settings)

    assert dark_result.mean() > bright_result.mean()


def test_invert_negative_bw_outputs_grayscale_like_result():
    settings = ProcessingSettings(film_type=FilmType.BW_NEGATIVE)
    image = np.zeros((10, 10, 3), dtype=np.uint8)
    image[:, :, 0] = 50
    image[:, :, 1] = 60
    image[:, :, 2] = 70

    result = invert_negative(image, settings)

    assert result.shape == image.shape
    assert np.all(result[:, :, 0] == result[:, :, 1])
    assert np.all(result[:, :, 1] == result[:, :, 2])
