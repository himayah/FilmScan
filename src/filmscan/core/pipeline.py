from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from filmscan.core.frame_detector import detect_frames
from filmscan.core.invert import invert_negative
from filmscan.core.loader import list_images, load_image_rgb
from filmscan.core.perspective import warp_frame_to_rectangle
from filmscan.models.film_format import get_format_spec
from filmscan.models.settings import ProcessingSettings

_OUTPUT_EXTENSIONS = {"tiff": "tif", "png": "png", "jpeg": "jpg"}


@dataclass
class ProcessedFrame:
    source_path: Path
    frame_index: int
    image: np.ndarray  # 最終的なポジ画像 (RGB, uint8)


@dataclass
class ProcessingFailure:
    """1枚の撮影画像の処理に失敗した際の記録(ファイルパスと失敗理由)。"""

    source_path: Path
    reason: str


@dataclass
class ProcessingResult:
    frames: list[ProcessedFrame]
    failures: list[ProcessingFailure]


def process_image_file(path: Path, settings: ProcessingSettings) -> list[ProcessedFrame]:
    """1枚の撮影画像から、検出した各コマについて歪み補正・反転まで行った結果を返す。"""
    image_rgb = load_image_rgb(path)
    spec = get_format_spec(settings.film_format)
    frames = detect_frames(image_rgb, settings)

    results: list[ProcessedFrame] = []
    for frame in frames:
        rectified = warp_frame_to_rectangle(image_rgb, frame.quad, spec)
        positive = invert_negative(rectified, settings)
        results.append(ProcessedFrame(source_path=path, frame_index=frame.index, image=positive))
    return results


def process_folder(folder: Path, settings: ProcessingSettings) -> ProcessingResult:
    """フォルダ内の全撮影画像を一括処理する。1枚の検出に失敗しても他の画像の処理は継続し、
    失敗したファイルはパスと理由を `ProcessingResult.failures` に記録する(握りつぶさない)。
    """
    frames: list[ProcessedFrame] = []
    failures: list[ProcessingFailure] = []
    for path in list_images(folder):
        try:
            frames.extend(process_image_file(path, settings))
        except Exception as exc:
            failures.append(ProcessingFailure(source_path=path, reason=str(exc)))
    return ProcessingResult(frames=frames, failures=failures)


def save_processed_frame(
    frame: ProcessedFrame, output_dir: Path, output_format: str = "tiff", quality: int = 95
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    ext = _OUTPUT_EXTENSIONS.get(output_format, "tif")
    out_path = output_dir / f"{frame.source_path.stem}_f{frame.frame_index + 1:02d}.{ext}"
    image = Image.fromarray(frame.image)
    if output_format == "jpeg":
        save_kwargs: dict[str, object] = {"quality": quality}
    elif output_format == "tiff":
        save_kwargs = {"compression": "tiff_lzw"}  # 可逆圧縮でファイルサイズを抑える
    else:
        save_kwargs = {}
    image.save(out_path, **save_kwargs)
    return out_path
