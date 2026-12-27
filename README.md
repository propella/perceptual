# perceptual

展覧会情報自動収集: https://propella.github.io/perceptual/

## セットアップ

```bash
uv sync --dev
```

## 実行

```bash
uv run python -m scripts.main
```

出力ファイル:
- `docs/data/exhibitions.json`
- `docs/data/exhibitions.ics`

## 展覧会を手で登録する

会期がかなり先の展覧会は、美術館の公式ページで会期を確認して `scripts/manual_exhibitions.json` に書きます。
題名にキーワード(`scripts/filters.py`)が含まれる必要があります。作家名は `ARTIST_KEYWORDS` に追加できます。
ほかの情報源に同じ展覧会が載ったら、重複を避けるためファイルから消します。

## テスト

```bash
uv run pytest
```

カバレッジ付き:

```bash
uv run pytest --cov=scripts
```

## リンター

```bash
uv run ruff check scripts tests
```

## フロントエンド確認

```bash
uv run python -m http.server 8000 -d docs
# http://localhost:8000 で表示確認
```

## CI/CD

- PR 作成時: CI が自動でテスト実行
- main マージ: 自動デプロイ (GitHub Pages)
- 毎日 18:00 JST にスクレイピング自動実行
- 自動実行では前回の公開データ (`gh-pages`) を引き継ぎ、会期中の展示を残して終了した展示を除く
