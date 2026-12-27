# 009: 0件の情報源の調査・修正と警告

## 背景

2026-10-29 の Deploy (run 40904020243) で `tokyo_art_beat`・`icc`・`mot`・`nmao` が 0 件だった。
例外は出ておらず、ログは INFO の `Found 0 exhibitions` だけなので不具合に気づけない。

## 開発プラン

- [ ] `main`: 0 件とエラーの情報源を警告し、GitHub Actions では実行結果の画面にも表示する
- [ ] `tokyo_art_beat` の原因調査と修正
- [ ] `icc` の原因調査と修正
- [ ] `mot` の原因調査と修正
- [ ] `nmao` の原因調査と修正
- [ ] lint・テスト・`uv run python -m scripts.main` で動作確認
