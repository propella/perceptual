# 009: 会期中の展示が消え、終了した展示が残る問題の修正

## 背景

- `deploy.yml` は main を checkout してそのまま `scripts.main` を実行する。引き継ぎ元の `docs/data/exhibitions.json` は
  main にコミットされた 2026-03-09 時点のもので、前回の公開データ (gh-pages) ではない。
  そのため、サイトの一覧から外れたり取得に失敗したりした展示は、会期中でも次の実行で消える。
- `merge_exhibitions` は既存データだけ会期終了を確認し、新しく取得したデータは確認しない。
  そのため 2025-10-05 に終了した Maker Faire Tokyo 2025 が公開され続けている。

## 方針

- 収集の前に gh-pages の `data/exhibitions.json` を `docs/data/` に復元する。
  gh-pages がまだ無い場合だけ main のデータで続行し、それ以外の失敗ではジョブを止めて公開データを守る。
- 会期終了の確認は統合後の全件に対して行う。判定日は日本時間とする
  (Actions は UTC で、実際の実行時刻は日本時間の 0 時過ぎになることが多く、UTC では 1 日遅れるため)。
- 期間が不正な新規データが、同じ URL の正しい既存データを消さないよう、不正データは統合前に除く。

## 開発プラン

- [ ] `scripts/restore_published_data.sh` を追加し、`deploy.yml` の収集前に実行する
- [ ] `merge_exhibitions`: 新規データも含めて終了分を除く
- [ ] `main`: 判定日を日本時間にし、不正期間の除外を統合前に移す
- [ ] テスト追加 (公開データの復元、`main` 全体での引き継ぎと終了分の除外)
- [ ] lint・テスト・`uv run python -m scripts.main` で動作確認
