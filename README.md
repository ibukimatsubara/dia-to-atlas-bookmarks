# Dia bookmarks exporter

macOS上のDiaブラウザ（Chrome系）のブックマークを取得するシンプルなスクリプトです。ChatGPT Atlas等への移行の前段として利用できます。

## 前提
- macOS
- Diaのユーザデータが `~/Library/Application Support/Dia/User Data` に存在すること
- Python 3.10+（`uv` 経由で実行可能）

## 使い方
`uv` がある場合:

```bash
# 引数なし: output/bookmarks.html にNetscape HTMLを書き出し
uv run python dia_bookmarks.py

# プロファイルを絞りたい場合
uv run python dia_bookmarks.py --profile Default

# 保存先ディレクトリ/ファイルを変える場合
uv run python dia_bookmarks.py --output-dir exports           # exports/bookmarks.html へ
uv run python dia_bookmarks.py --format html -o mybms.html   # 任意パスに保存

# テキスト整形出力が必要な場合（標準出力）
uv run python dia_bookmarks.py --format text --profile Default
```

キャッシュ権限エラーが出る場合は一時キャッシュを使います:

```bash
UV_CACHE_DIR=$(mktemp -d) uv run python dia_bookmarks.py --profile Default
```

`uv` なしでも動作します:

```bash
python dia_bookmarks.py  # デフォルトで output/bookmarks.html
python dia_bookmarks.py --format text --profile Default
```

## 出力例
```
=== Profile: Default (/Users/you/Library/Application Support/Dia/User Data/Default/Bookmarks) ===
[Default] Bookmarks Bar/Favorites :: Google カレンダー - 2025年 7月 -> https://calendar.google.com/...
...
```

## フォーマット
- html (デフォルト): Netscape Bookmark形式。`--output-dir` 未指定なら `output/bookmarks.html` へ。
- text: 整形テキスト。`-o` でファイル保存、なければ標準出力。

## 仕組み
- Diaのプロファイルごとに `Bookmarks` JSON を走査し、Chrome互換の構造からURLをフラットに列挙しています。
- プロファイル/フォルダ/名前/URL を出力するシンプルなステップのみです。
