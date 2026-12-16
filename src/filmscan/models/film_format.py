from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class FilmFormat(Enum):
    FORMAT_35MM = "35mm"
    FORMAT_645 = "645"
    FORMAT_6X6 = "6x6"
    FORMAT_6X7 = "6x7"
    FORMAT_6X9 = "6x9"
    FORMAT_4X5 = "4x5"


@dataclass(frozen=True)
class FilmFormatSpec:
    format: FilmFormat
    label: str
    frame_size_mm: tuple[float, float]  # (長辺, 短辺)
    has_perforation: bool
    frames_per_shot_range: tuple[int, int]  # ライトボックス撮影1枚に写る想定コマ数

    @property
    def aspect_ratio(self) -> float:
        long_side, short_side = self.frame_size_mm
        return long_side / short_side


FILM_FORMAT_SPECS: dict[FilmFormat, FilmFormatSpec] = {
    FilmFormat.FORMAT_35MM: FilmFormatSpec(
        format=FilmFormat.FORMAT_35MM,
        label="35mm",
        frame_size_mm=(36.0, 24.0),
        has_perforation=True,
        frames_per_shot_range=(3, 6),
    ),
    FilmFormat.FORMAT_645: FilmFormatSpec(
        format=FilmFormat.FORMAT_645,
        label="ブローニー 6x4.5",
        frame_size_mm=(56.0, 42.0),
        has_perforation=False,
        frames_per_shot_range=(2, 3),
    ),
    FilmFormat.FORMAT_6X6: FilmFormatSpec(
        format=FilmFormat.FORMAT_6X6,
        label="ブローニー 6x6",
        frame_size_mm=(56.0, 56.0),
        has_perforation=False,
        frames_per_shot_range=(1, 2),
    ),
    FilmFormat.FORMAT_6X7: FilmFormatSpec(
        format=FilmFormat.FORMAT_6X7,
        label="ブローニー 6x7",
        frame_size_mm=(70.0, 56.0),
        has_perforation=False,
        frames_per_shot_range=(1, 2),
    ),
    FilmFormat.FORMAT_6X9: FilmFormatSpec(
        format=FilmFormat.FORMAT_6X9,
        label="ブローニー 6x9",
        frame_size_mm=(84.0, 56.0),
        has_perforation=False,
        frames_per_shot_range=(1, 1),
    ),
    FilmFormat.FORMAT_4X5: FilmFormatSpec(
        format=FilmFormat.FORMAT_4X5,
        label="4x5",
        frame_size_mm=(127.0, 101.6),
        has_perforation=False,
        frames_per_shot_range=(1, 1),
    ),
}


def get_format_spec(film_format: FilmFormat) -> FilmFormatSpec:
    return FILM_FORMAT_SPECS[film_format]
