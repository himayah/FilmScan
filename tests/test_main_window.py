from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from filmscan.ui import main_window as mw_module
from filmscan.ui.main_window import MainWindow


def _make_synthetic_strip_image() -> np.ndarray:
    """一コマ検出が3コマを返す合成ストリップ画像(test_frame_detectorと同じ構造)。"""
    height, width = 300, 900
    image = np.full((height, width, 3), 60, dtype=np.uint8)
    image[40:260, 20:880] = 220
    image[60:240, 30:150] = 80
    image[60:240, 160:280] = 110
    image[60:240, 290:410] = 140
    return image


@pytest.fixture
def dialog_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    """QMessageBoxの各静的メソッド呼び出しを記録する。

    exec()自体はconftest.pyのautouseフィクスチャで常に無害化されているため、
    ここでは「どのダイアログが、どんなタイトル・本文で呼ばれたか」の記録に専念する。
    """
    calls: list[tuple[str, str, str]] = []

    def _record(kind: str):
        def _fn(parent, title, text, *args, **kwargs):
            calls.append((kind, title, text))

        return _fn

    monkeypatch.setattr(mw_module.QMessageBox, "warning", staticmethod(_record("warning")))
    monkeypatch.setattr(mw_module.QMessageBox, "information", staticmethod(_record("information")))
    monkeypatch.setattr(mw_module.QMessageBox, "critical", staticmethod(_record("critical")))
    return calls


def test_on_run_with_all_successful_images_enables_export(qtbot, tmp_path, dialog_calls):
    Image.fromarray(_make_synthetic_strip_image()).save(tmp_path / "good.jpg")

    window = MainWindow()
    qtbot.addWidget(window)
    window.input_folder = tmp_path

    window._on_run()

    assert len(window.processed_frames) == 3
    assert window.export_button.isEnabled()
    assert dialog_calls == []  # 全件成功時はサマリ警告を出さない


def test_on_run_reports_failures_in_summary_dialog(qtbot, tmp_path, dialog_calls):
    Image.fromarray(_make_synthetic_strip_image()).save(tmp_path / "good.jpg")
    (tmp_path / "broken.jpg").write_bytes(b"not an image")

    window = MainWindow()
    qtbot.addWidget(window)
    window.input_folder = tmp_path

    window._on_run()

    assert len(window.processed_frames) == 3
    assert len(dialog_calls) == 1
    kind, _title, text = dialog_calls[0]
    assert kind == "warning"
    assert "broken.jpg" in text
    assert "失敗: 1件" in text


def test_on_export_reports_write_failures_in_summary_dialog(qtbot, tmp_path, dialog_calls, monkeypatch):
    Image.fromarray(_make_synthetic_strip_image()).save(tmp_path / "good.jpg")

    window = MainWindow()
    qtbot.addWidget(window)
    window.input_folder = tmp_path
    window._on_run()
    assert dialog_calls == []

    output_dir = tmp_path / "out"
    monkeypatch.setattr(
        mw_module.QFileDialog,
        "getExistingDirectory",
        staticmethod(lambda *args, **kwargs: str(output_dir)),
    )

    original_save = mw_module.save_processed_frame
    call_count = {"n": 0}

    def _flaky_save(frame, out_dir, output_format, quality):
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise OSError("disk full (simulated)")
        return original_save(frame, out_dir, output_format, quality)

    monkeypatch.setattr(mw_module, "save_processed_frame", _flaky_save)

    window._on_export()

    assert window.settings.output_dir == output_dir
    assert len(dialog_calls) == 1
    kind, _title, text = dialog_calls[0]
    assert kind == "warning"
    assert "disk full" in text
    assert "失敗: 1件" in text


def test_modal_dialog_exec_never_blocks_even_without_explicit_mocking(qtbot):
    """conftest.py の autouse フィクスチャによる保護そのものを検証する回帰テスト。

    このテストはQMessageBoxを意図的にモックしていない。もしautouseフィクスチャが
    無効化・削除されていれば、box.exec() がイベントループをブロックしてこのテストが
    ハングし(タイムアウトするか、プロセスが残る)、保護が壊れたことにすぐ気づける。
    """
    from PySide6.QtWidgets import QMessageBox

    box = QMessageBox()
    box.setText("regression check")
    result = box.exec()

    assert result == QMessageBox.StandardButton.Ok
