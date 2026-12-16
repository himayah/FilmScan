"""pytest全体の共通設定。

GUIテスト(pytest-qt)はQt側のウィンドウシステム接続を必要とするが、ヘッドレスな
CI環境や、本リポジトリの開発でよく使われるオフスクリーン実行(手動検証スクリプトを
含む)では実ディスプレイがない。QApplicationが生成される前にQT_QPA_PLATFORMを
offscreenへ固定しておくことで、GUI関連のテストがディスプレイの有無に左右されず
常に同じ条件で実行され、かつモーダルダイアログ等が実画面を必要として固まる事態を
避ける。
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402  (QT_QPA_PLATFORM の設定より後にQtへ依存するものをimportする)
from PySide6.QtWidgets import QMessageBox  # noqa: E402


@pytest.fixture(autouse=True)
def _prevent_modal_dialog_hangs(monkeypatch: pytest.MonkeyPatch) -> None:
    """QMessageBoxのexec()を常に即時リターンへ差し替える(全テストに自動適用)。

    MainWindowはエラー・警告をQMessageBoxのモーダルダイアログで表示するが、
    exec()は独自のイベントループを回して呼び出し元をブロックする。GUI統合テストの
    中でこれを素通りさせると、ダイアログが実際には画面に出ない(操作してOKを押す
    手段がない)オフスクリーン実行環境ではテストプロセスがハングしたまま終了しなく
    なる。個々のテストでモックを書き忘れても同じ事故が起きないよう、ここで
    autouseにして構造的に塞いでおく。

    表示内容(タイトル・本文)を検証したいテストは、`QMessageBox.warning` 等の
    個別メソッドを別途 monkeypatch すること(execだけを塞ぐこのフィクスチャとは
    独立して動作する)。
    """
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.Ok)
