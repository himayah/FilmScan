from __future__ import annotations

import cv2
import numpy as np
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QWidget,
)

from filmscan.core.pipeline import ProcessedFrame

_THUMBNAIL_SIZE = 120


def numpy_rgb_to_qpixmap(image: np.ndarray) -> QPixmap:
    image = np.ascontiguousarray(image)
    height, width, _channels = image.shape
    qimage = QImage(image.data, width, height, width * 3, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(qimage.copy())


def _make_thumbnail_pixmap(image: np.ndarray, size: int = _THUMBNAIL_SIZE) -> QPixmap:
    """サムネイル用の縮小済みQPixmapを作る。

    フル解像度のコマ画像(長辺2000px級)を一度そのままQImage/QPixmap化してから
    縮小すると、サムネイル1枚あたり数MB規模の無駄なメモリ確保・変換コストが
    発生する。先にnumpy配列の段階で縮小してからQImage化することでこれを避ける。
    """
    height, width = image.shape[:2]
    scale = size / max(height, width)
    if scale < 1.0:
        small = cv2.resize(
            image,
            (max(1, round(width * scale)), max(1, round(height * scale))),
            interpolation=cv2.INTER_AREA,
        )
    else:
        small = image
    pixmap = numpy_rgb_to_qpixmap(small)
    return pixmap.scaled(
        size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )


class PreviewPanel(QWidget):
    """処理結果のサムネイル一覧と、選択中コマの拡大プレビューを表示するパネル。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._frames: list[ProcessedFrame] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QHBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.thumb_list = QListWidget()
        self.thumb_list.setIconSize(QSize(_THUMBNAIL_SIZE, _THUMBNAIL_SIZE))
        self.thumb_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.thumb_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.thumb_list.currentRowChanged.connect(self._on_selection_changed)
        splitter.addWidget(self.thumb_list)

        self.preview_label = QLabel("プレビューなし")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumSize(400, 400)
        splitter.addWidget(self.preview_label)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter)

    def set_frames(self, frames: list[ProcessedFrame]) -> None:
        self._frames = frames
        self.thumb_list.clear()
        for frame in frames:
            icon_pixmap = _make_thumbnail_pixmap(frame.image)
            item = QListWidgetItem(f"{frame.source_path.stem} #{frame.frame_index + 1}")
            item.setIcon(QIcon(icon_pixmap))
            self.thumb_list.addItem(item)
        if frames:
            self.thumb_list.setCurrentRow(0)
        else:
            self.preview_label.setText("プレビューなし")
            self.preview_label.setPixmap(QPixmap())

    def _on_selection_changed(self, row: int) -> None:
        if row < 0 or row >= len(self._frames):
            return
        frame = self._frames[row]
        pixmap = numpy_rgb_to_qpixmap(frame.image)
        scaled = pixmap.scaled(
            self.preview_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)
