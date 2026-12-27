# 009: 0件の情報源の調査・修正と警告

## 背景

2026-10-29 の Deploy (run 40904020243) で `tokyo_art_beat`・`icc`・`mot`・`nmao` が 0 件だった。
例外は出ておらず、ログは INFO の `Found 0 exhibitions` だけなので不具合に気づけない。

## 開発プラン

- [x] `main`: 0 件とエラーの情報源を警告し、GitHub Actions では実行結果の画面にも表示する
- [x] `tokyo_art_beat` の原因調査と修正
- [x] `icc` の原因調査と修正
- [x] `mot` の原因調査と修正
- [x] `nmao` の原因調査と修正
- [x] lint・テスト・`uv run python -m scripts.main` で動作確認

## 調査結果 (2026-12-27 に実際のページで確認)

4 つともサイトには展示があり、取得側の不具合だった。

| 情報源 | 原因 | 修正 |
|---|---|---|
| `tokyo_art_beat` | `__NEXT_DATA__` の日付・会場の項目名が違っていた (`scheduleStartsOn` / `scheduleEndsOn` / `venue`) | 実際の項目名で読む。URL に `/events/-/` を付ける。分類を `tags` に入れる |
| `icc` | 同じ年に終わる展示は終了日の年が省略される (`2026年6月20日（土）—11月8日（日）`) | 年の省略に対応 |
| `mot` | 同上 | ページの元データの JSON を直接読む (Playwright 不要) |
| `nmao` | HTML の構造が変わり、題名と日付がリンクの隣になくなった | 展示ごとのカードから読む |
