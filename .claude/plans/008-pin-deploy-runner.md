# 008: Deploy の実行環境を ubuntu-24.04 に固定

## 背景

毎日の Deploy が 2026-10-30 (run 41080237667) から失敗し続けている。

- 最後に成功した run 40904020243 (10-29) の実行環境は `ubuntu-24.04`、最初に失敗した run 41080237667 は `ubuntu-26.04`。コミット (759144e) と Playwright (1.58.0) は同じ。
- `ubuntu-latest` の指す先が 26.04 に変わり、`playwright install chromium --with-deps` が
  `Playwright does not support chromium on ubuntu26.04-x64` で失敗している。

## 方針

`deploy.yml` の実行環境を `ubuntu-24.04` に固定する。最後に成功した構成に戻すだけで変更が最小であり、
`ubuntu-latest` の切り替わりで再び止まることも防げる。Playwright の更新はブラウザも変わるため別の課題とする。

## 開発プラン

- [x] `deploy.yml`: `runs-on` を `ubuntu-24.04` に固定する
- [x] Playwright 更新と 26.04 への移行をバックログに記録する
- [x] lint・テスト (Ubuntu 24.04)
- [ ] 実サイトからの収集と公開の確認: 作業環境から展覧会サイトと Playwright の配布元に接続できず未確認。マージ後の Deploy で確認する
