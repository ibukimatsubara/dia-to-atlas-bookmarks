# Dia bookmarks exporter

macOS上のDiaブラウザ（Chrome系）のブックマークを取得するシンプルなスクリプトです。ChatGPT Atlas等への移行の前段として利用できます。

## 前提
- macOS
- Diaのユーザデータが `~/Library/Application Support/Dia/User Data` に存在すること
- Python 3.10+（`uv` 経由で実行可能）

## 使い方
`uv` がある場合:

```bash
uv run python dia_bookmarks.py            # 全プロファイルを一覧
uv run python dia_bookmarks.py --profile Default  # プロファイルを指定
```

キャッシュ権限エラーが出る場合は一時キャッシュを使います:

```bash
UV_CACHE_DIR=$(mktemp -d) uv run python dia_bookmarks.py --profile Default
```

`uv` なしでも動作します:

```bash
python dia_bookmarks.py --profile Default
```

## 出力例
```
=== Profile: Default (/Users/you/Library/Application Support/Dia/User Data/Default/Bookmarks) ===
[Default] Bookmarks Bar/Favorites :: Google カレンダー - 2025年 7月 -> https://calendar.google.com/...
...
```

## 仕組み
- Diaのプロファイルごとに `Bookmarks` JSON を走査し、Chrome互換の構造からURLをフラットに列挙しています。
- プロファイル/フォルダ/名前/URL を出力するシンプルなステップのみです。
