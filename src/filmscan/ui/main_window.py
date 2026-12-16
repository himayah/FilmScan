from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from filmscan.core.pipeline import ProcessedFrame, process_folder, save_processed_frame
from filmscan.models.settings import ProcessingSettings
from filmscan.ui.params_panel import ParamsPanel
from filmscan.ui.preview_panel import PreviewPanel

_MAX_FAILURE_LINES = 20


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("FilmScan")
        self.resize(1200, 800)

        self.settings = ProcessingSettings()
        self.input_folder: Path | None = None
        self.processed_frames: list[ProcessedFrame] = []

        self._build_ui()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)

        toolbar_layout = QHBoxLayout()
        self.select_folder_button = QPushButton("フォルダを選択")
        self.select_folder_button.clicked.connect(self._on_select_folder)
        toolbar_layout.addWidget(self.select_folder_button)

        self.run_button = QPushButton("一括処理を実行")
        self.run_button.clicked.connect(self._on_run)
        self.run_button.setEnabled(False)
        toolbar_layout.addWidget(self.run_button)

        self.export_button = QPushButton("書き出し")
        self.export_button.clicked.connect(self._on_export)
        self.export_button.setEnabled(False)
        toolbar_layout.addWidget(self.export_button)

        toolbar_layout.addStretch(1)
        root_layout.addLayout(toolbar_layout)

        body_layout = QHBoxLayout()

        self.params_panel = ParamsPanel(self.settings)
        self.params_panel.setMaximumWidth(280)
        body_layout.addWidget(self.params_panel)

        self.preview_panel = PreviewPanel()
        body_layout.addWidget(self.preview_panel, stretch=1)

        root_layout.addLayout(body_layout)

    def _on_select_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "撮影画像フォルダを選択")
        if not folder:
            return
        self.input_folder = Path(folder)
        self.run_button.setEnabled(True)

    def _on_run(self) -> None:
        if self.input_folder is None:
            return
        try:
            result = process_folder(self.input_folder, self.settings)
        except Exception as exc:
            QMessageBox.critical(self, "エラー", f"処理中にエラーが発生しました:\n{exc}")
            return

        self.processed_frames = result.frames
        self.preview_panel.set_frames(self.processed_frames)
        self.export_button.setEnabled(bool(self.processed_frames))

        if result.failures:
            lines = [f"- {f.source_path.name}: {f.reason}" for f in result.failures]
            QMessageBox.warning(
                self,
                "一部の画像の処理に失敗しました",
                f"成功: {len(self.processed_frames)}コマ / 失敗: {len(result.failures)}件\n\n"
                + _format_detail_lines(lines),
            )
        elif not self.processed_frames:
            QMessageBox.warning(self, "結果なし", "フォルダ内から処理できる画像が見つかりませんでした。")

    def _on_export(self) -> None:
        if not self.processed_frames:
            return
        initial_dir = str(self.settings.output_dir) if self.settings.output_dir else ""
        output_dir = QFileDialog.getExistingDirectory(self, "書き出し先フォルダを選択", initial_dir)
        if not output_dir:
            return
        output_path = Path(output_dir)
        self.settings.output_dir = output_path

        saved = 0
        errors: list[str] = []
        for frame in self.processed_frames:
            try:
                save_processed_frame(
                    frame, output_path, self.settings.output_format, self.settings.output_quality
                )
                saved += 1
            except Exception as exc:
                errors.append(f"{frame.source_path.stem} #{frame.frame_index + 1}: {exc}")

        if errors:
            QMessageBox.warning(
                self,
                "一部のファイルの書き出しに失敗しました",
                f"成功: {saved}件 / 失敗: {len(errors)}件\n\n" + _format_detail_lines(errors),
            )
        else:
            QMessageBox.information(self, "完了", f"{saved}件のコマを書き出しました。")


def _format_detail_lines(lines: list[str]) -> str:
    shown = lines[:_MAX_FAILURE_LINES]
    text = "\n".join(shown)
    remaining = len(lines) - len(shown)
    if remaining > 0:
        text += f"\n...他{remaining}件"
    return text
