from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from filmscan.models.film_format import FILM_FORMAT_SPECS, FilmFormat
from filmscan.models.settings import FilmType, ProcessingSettings

_OUTPUT_FORMATS = [("TIFF", "tiff"), ("PNG", "png"), ("JPEG", "jpeg")]


class ParamsPanel(QWidget):
    """判型・フィルム種別・補正パラメータ・出力設定を編集するパネル。"""

    settings_changed = Signal()

    def __init__(self, settings: ProcessingSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        film_group = QGroupBox("フィルム")
        film_form = QFormLayout(film_group)

        self.format_combo = QComboBox()
        for fmt in FilmFormat:
            self.format_combo.addItem(FILM_FORMAT_SPECS[fmt].label, fmt)
        self.format_combo.setCurrentIndex(list(FilmFormat).index(self.settings.film_format))
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)
        film_form.addRow("判型", self.format_combo)

        self.type_combo = QComboBox()
        self.type_combo.addItem("カラーネガ", FilmType.COLOR_NEGATIVE)
        self.type_combo.addItem("白黒ネガ", FilmType.BW_NEGATIVE)
        self.type_combo.setCurrentIndex(0 if self.settings.film_type == FilmType.COLOR_NEGATIVE else 1)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        film_form.addRow("種別", self.type_combo)

        layout.addWidget(film_group)

        detect_group = QGroupBox("コマ検出")
        detect_form = QFormLayout(detect_group)

        self.min_area_spin = QDoubleSpinBox()
        self.min_area_spin.setRange(0.1, 99.0)
        self.min_area_spin.setSingleStep(0.1)
        self.min_area_spin.setSuffix(" %")
        self.min_area_spin.setToolTip(
            "ストリップ幅に対して検出領域の幅がこの比率未満なら誤検出として捨てる"
        )
        self.min_area_spin.setValue(self.settings.min_frame_area_ratio * 100.0)
        self.min_area_spin.valueChanged.connect(self._on_min_area_changed)
        detect_form.addRow("最小コマ幅の比率", self.min_area_spin)

        layout.addWidget(detect_group)

        adjust_group = QGroupBox("補正パラメータ")
        adjust_form = QFormLayout(adjust_group)

        self.awb_checkbox = QCheckBox("オートホワイトバランス")
        self.awb_checkbox.setToolTip("カラーネガのオレンジベースをチャンネル別オートレベルで除去する")
        self.awb_checkbox.setChecked(self.settings.auto_white_balance)
        self.awb_checkbox.toggled.connect(self._on_awb_toggled)
        adjust_form.addRow(self.awb_checkbox)

        self.shadow_spin = QDoubleSpinBox()
        self.shadow_spin.setRange(0.0, 10.0)
        self.shadow_spin.setSingleStep(0.1)
        self.shadow_spin.setValue(self.settings.shadow_clip_percent)
        self.shadow_spin.valueChanged.connect(self._on_shadow_changed)
        adjust_form.addRow("シャドウクリップ(%)", self.shadow_spin)

        self.highlight_spin = QDoubleSpinBox()
        self.highlight_spin.setRange(0.0, 10.0)
        self.highlight_spin.setSingleStep(0.1)
        self.highlight_spin.setValue(self.settings.highlight_clip_percent)
        self.highlight_spin.valueChanged.connect(self._on_highlight_changed)
        adjust_form.addRow("ハイライトクリップ(%)", self.highlight_spin)

        layout.addWidget(adjust_group)

        output_group = QGroupBox("出力設定")
        output_form = QFormLayout(output_group)

        self.output_format_combo = QComboBox()
        for label, value in _OUTPUT_FORMATS:
            self.output_format_combo.addItem(label, value)
        format_values = [value for _label, value in _OUTPUT_FORMATS]
        self.output_format_combo.setCurrentIndex(
            format_values.index(self.settings.output_format)
            if self.settings.output_format in format_values
            else 0
        )
        self.output_format_combo.currentIndexChanged.connect(self._on_output_format_changed)
        output_form.addRow("出力形式", self.output_format_combo)

        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(1, 100)
        self.quality_spin.setValue(self.settings.output_quality)
        self.quality_spin.setToolTip("JPEG書き出し時の品質(TIFF/PNGでは無視される)")
        self.quality_spin.valueChanged.connect(self._on_quality_changed)
        output_form.addRow("JPEG品質", self.quality_spin)

        layout.addWidget(output_group)
        layout.addStretch(1)

        self._update_dependent_enabled_states()

    def _update_dependent_enabled_states(self) -> None:
        # auto_white_balanceはカラーネガにのみ適用される(invert.py参照)。
        self.awb_checkbox.setEnabled(self.settings.film_type == FilmType.COLOR_NEGATIVE)
        # JPEG品質はoutput_format=="jpeg"の場合のみ意味を持つ。
        self.quality_spin.setEnabled(self.settings.output_format == "jpeg")

    def _on_format_changed(self, index: int) -> None:
        self.settings.film_format = self.format_combo.itemData(index)
        self.settings_changed.emit()

    def _on_type_changed(self, index: int) -> None:
        self.settings.film_type = self.type_combo.itemData(index)
        self._update_dependent_enabled_states()
        self.settings_changed.emit()

    def _on_min_area_changed(self, value: float) -> None:
        self.settings.min_frame_area_ratio = value / 100.0
        self.settings_changed.emit()

    def _on_awb_toggled(self, checked: bool) -> None:
        self.settings.auto_white_balance = checked
        self.settings_changed.emit()

    def _on_shadow_changed(self, value: float) -> None:
        self.settings.shadow_clip_percent = value
        self.settings_changed.emit()

    def _on_highlight_changed(self, value: float) -> None:
        self.settings.highlight_clip_percent = value
        self.settings_changed.emit()

    def _on_output_format_changed(self, index: int) -> None:
        self.settings.output_format = self.output_format_combo.itemData(index)
        self._update_dependent_enabled_states()
        self.settings_changed.emit()

    def _on_quality_changed(self, value: int) -> None:
        self.settings.output_quality = value
        self.settings_changed.emit()
