# FilmScan

スマートフォンでライトボックス上の現像済みフィルムを撮影した画像から、**一コマの自動切り出し**・**台形歪み補正**・**ネガポジ反転**を一括で行うデスクトップアプリです。

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

> **このリポジトリについて**: 本プロジェクトは、コード・設計書・マニュアル・README を含むすべてのファイルを [Claude](https://claude.com/) (Anthropic製AI) が生成しています。人手でのレビューは行われていますが、実運用で使用する際は内容を確認のうえ自己責任でご利用ください。

## これは何をするアプリか

```mermaid
flowchart LR
    A["📷 スマホで撮影した\nライトボックス上のフィルム画像"] --> B["① 一コマ自動切り出し"]
    B --> C["② 台形歪み補正"]
    C --> D["③ ネガポジ反転"]
    D --> E["🖼 ポジ画像を書き出し\n(TIFF/PNG/JPEG)"]
```

ライトボックスにフィルムをそのまま置いて真上からスマホで撮影するだけで、複数コマが写った1枚の画像から各コマを自動検出し、スマホの手持ち撮影による遠近歪みを補正し、ネガ特有の色反転(カラーネガのオレンジベース除去を含む)までを自動で行います。

- 対応判型: **35mm** / **ブローニー**(6×4.5, 6×6, 6×7, 6×9) / **4×5**
- 対応フィルム種別: **カラーネガ** / **白黒ネガ**
- 対応OS: **Windows**(PySide6採用により将来的にmacOS/Linuxへの展開も想定)

## クイックスタート

```powershell
git clone https://github.com/himayah/FilmScan.git
cd FilmScan
.\run_filmscan.bat
```

`run_filmscan.bat` をダブルクリックするだけで、依存関係の同期からアプリ起動まで一発で行います。初めてのPCで一からセットアップする手順や操作方法は **[docs/MANUAL.md](docs/MANUAL.md)** を参照してください。

## ドキュメント

| ドキュメント | 内容 |
|---|---|
| [docs/MANUAL.md](docs/MANUAL.md) | 真っ新な環境からのセットアップ・起動・操作マニュアル |
| [docs/DESIGN.md](docs/DESIGN.md) | アーキテクチャ・処理アルゴリズム・データモデルの設計書 |

## ディレクトリ構成

```
42_FilmScan/
  run_filmscan.bat        # Windows向け一発起動バッチファイル
  pyproject.toml          # uv / hatchling によるパッケージ定義
  src/filmscan/
    main.py               # エントリポイント
    ui/                   # PySide6によるGUI(画面制御のみ)
    core/                 # 画像処理ロジック(検出・補正・反転・パイプライン)
    models/               # 判型・処理パラメータのデータ定義
  tests/                  # pytestによるユニットテスト
  docs/                   # 設計書・マニュアル
```

詳細は [docs/DESIGN.md](docs/DESIGN.md) を参照してください。

## 開発者向け

```powershell
uv sync            # 依存関係のインストール
uv run filmscan     # 起動
uv run pytest       # テスト実行
```

## ライセンス

[Apache License 2.0](LICENSE) のもとで公開しています。
