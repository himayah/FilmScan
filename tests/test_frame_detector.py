from __future__ import annotations

import numpy as np

from filmscan.core.frame_detector import detect_frames
from filmscan.models.film_format import FilmFormat
from filmscan.models.settings import FilmType, ProcessingSettings


def _make_synthetic_strip(num_frames: int = 3, scale: int = 1) -> np.ndarray:
    """周囲(机)より明るいライトボックス上に、未露光マージンより暗いコマが並ぶ合成ストリップを作る。

    `scale` を上げると全体の寸法を整数倍し、高解像度画像を模擬できる
    (detect_strip_region のダウンサンプリング処理を検証するために使う)。
    """
    height, width = 300 * scale, 900 * scale
    image = np.full((height, width, 3), 60, dtype=np.uint8)  # 周囲の暗い机

    strip_top, strip_bottom = 40 * scale, 260 * scale
    strip_left, strip_right = 20 * scale, 880 * scale
    image[strip_top:strip_bottom, strip_left:strip_right] = 220  # 未露光フィルムベース(明るい)

    inner_top, inner_bottom = strip_top + 20 * scale, strip_bottom - 20 * scale
    frame_area_width = strip_right - strip_left - 20 * scale
    frame_width = frame_area_width // num_frames
    margin = 8 * scale

    for i in range(num_frames):
        x0 = strip_left + 10 * scale + i * frame_width + margin
        x1 = strip_left + 10 * scale + (i + 1) * frame_width - margin
        color = 80 + i * 30
        image[inner_top:inner_bottom, x0:x1] = color

    return image


def test_detect_frames_finds_expected_number_of_frames():
    image = _make_synthetic_strip(num_frames=3)
    settings = ProcessingSettings(film_format=FilmFormat.FORMAT_35MM, film_type=FilmType.COLOR_NEGATIVE)

    frames = detect_frames(image, settings)

    assert len(frames) == 3
    for frame in frames:
        assert frame.quad.shape == (4, 2)


def test_detect_frames_single_frame_format_returns_one_frame():
    image = _make_synthetic_strip(num_frames=1)
    settings = ProcessingSettings(film_format=FilmFormat.FORMAT_4X5, film_type=FilmType.COLOR_NEGATIVE)

    frames = detect_frames(image, settings)

    assert len(frames) == 1


def test_detect_frames_handles_large_images_via_downsampling():
    """長辺が _DETECTION_MAX_DIM を超える高解像度画像でも、ダウンサンプリング経由で
    ストリップ検出が機能し、座標が元解像度に正しくスケールバックされることを確認する。
    """
    image = _make_synthetic_strip(num_frames=3, scale=3)  # 900x2700px (長辺1600pxを超える)
    settings = ProcessingSettings(film_format=FilmFormat.FORMAT_35MM, film_type=FilmType.COLOR_NEGATIVE)

    frames = detect_frames(image, settings)

    assert len(frames) == 3
    for frame in frames:
        # 元画像の範囲内に収まっていること(スケールバックが誤っていると範囲外に出る)
        assert np.all(frame.quad[:, 0] >= -1) and np.all(frame.quad[:, 0] <= image.shape[1] + 1)
        assert np.all(frame.quad[:, 1] >= -1) and np.all(frame.quad[:, 1] <= image.shape[0] + 1)


def test_detect_frames_handles_portrait_oriented_strip():
    """スマホを縦に構えて撮影した場合(画像内でストリップが縦長になる)でも検出できることを
    確認する(_warp_strip_to_rectangle のportrait分岐のカバレッジ)。
    """
    image = _make_synthetic_strip(num_frames=3)
    rotated = np.ascontiguousarray(np.rot90(image))
    settings = ProcessingSettings(film_format=FilmFormat.FORMAT_35MM, film_type=FilmType.COLOR_NEGATIVE)

    frames = detect_frames(rotated, settings)

    assert len(frames) == 3


def test_detect_frames_falls_back_to_single_frame_when_boundaries_are_ambiguous():
    """コマ間マージンの手がかりがない(一様な明るさの)ストリップでは、境界候補が
    判型の想定範囲内に収まらず、フェイルセーフでストリップ全体が1コマとして
    扱われることを確認する。
    """
    height, width = 300, 900
    image = np.full((height, width, 3), 60, dtype=np.uint8)
    image[40:260, 20:880] = 150  # マージンとコマの区別がつかない一様な帯

    settings = ProcessingSettings(film_format=FilmFormat.FORMAT_35MM, film_type=FilmType.COLOR_NEGATIVE)

    frames = detect_frames(image, settings)

    assert len(frames) == 1


def test_detect_frames_ignores_subject_texture_noise():
    """コマ内部の被写体模様による小さな輝度変化が、コマ間マージンによる本物の境界と
    誤って検出されないことを確認する(突出度 (prominence) によるノイズ除外の検証)。
    """
    image = _make_synthetic_strip(num_frames=3)
    # 1コマ目の内部に、マージンほど強くない小さな輝度変化(被写体の模様を模す)を加える
    patch = image[100:150, 150:200].astype(np.int16)
    image[100:150, 150:200] = np.clip(patch + 15, 0, 255).astype(np.uint8)

    settings = ProcessingSettings(film_format=FilmFormat.FORMAT_35MM, film_type=FilmType.COLOR_NEGATIVE)

    frames = detect_frames(image, settings)

    assert len(frames) == 3
