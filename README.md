# Dia → ChatGPT Atlas bookmark exporter

macOS版DiaのブックマークをNetscape HTMLに出力し、Atlasのブックマーク画面右上「…」→Importでそのまま読み込める形に整えます。

## 前提
- macOS
- Diaデータ: `~/Library/Application Support/Dia/User Data`
- Python 3.10+（`uv` があれば `uv run` 可）

## 使い方（最短）
```bash
uv run python dia_bookmarks.py           # output/bookmarks.html を生成
```
1. 上のコマンドで `output/bookmarks.html` ができます。
2. ChatGPT Atlas → Bookmarksページ → 右上「…」→ Import → `output/bookmarks.html` を指定。
