# 008: 展覧会の絞り込み精度の改善

## 背景

- `scripts/filters.py` は題名・説明文・タグのキーワードで絞り込むが、掲載データの `description` が全件 `null` のため、ほぼ題名だけで判定している。
- 「光」「音」などの 1 文字キーワードが人名や無関係な熟語に部分一致する。
  - 例: 平良**光**子、安野**光**雅、**光**安義**光** (掲載済み)、岩合**光**昭、上白石萌**音**、撮**影**局、観**光**
- 逆に、題名にキーワードがない展示は落ちる。
  - 例: 東京都現代美術館「ブライアン・イーノ展」、国立国際美術館「コレクション2」(出品作家にジャン・ティンゲリー)

## 調査結果 (2026-12-27、各サイトをブラウザで確認)

一覧ページには説明文がないが、詳細ページの HTML には含まれている (JavaScript の実行は不要)。

| 情報源 | 説明文の場所 |
|--------|--------------|
| `bijutsu_techo` | `.c_detail-main__body` (og:description は途中で切れる) |
| `artscape` | `meta[property="og:description"]` (全文) |
| `artagenda` | `#exAbout p` (og:description は定型文) |
| `mot` | `.c-mf-richtext p` (og:description は館の紹介文) |
| `mori_art_museum` | `.content-main article p` |
| `design_sight` | `article.mainArea .clmBody p` |
| `nmao` | `.pagebody .overflow p` |
| `kanazawa21` | `.section__body > .content p` (og:description は館の紹介文) |
| `icc` | `meta[property="og:description"]` (冒頭のみ) |

- `tokyo_art_beat` は一覧だけで 1,000 件あり、毎日の詳細取得は負荷が大きいため対象外。分類 (`categories`) をタグとして使う方がよい。
- `nt` / `maker_faire` / `hakubutsu_fes` はタグで必ず一致するため対象外。

---

## 開発プラン

### 判定ルール (`scripts/filters.py`)

- [x] 強いキーワード (ジャンル名・作家名) は題名・タグ・説明文のどこにあっても一致とする
- [x] 「光」「影」「音」は前後が漢字でないとき、または「音響」「陰影」などの熟語のときだけ一致とする
- [x] 「光」「空間」「インスタレーション」など一般的な語は、題名・タグなら 1 語、説明文だけなら 3 種類以上で一致とする
- [x] 長い説明文では冒頭 1,200 字だけを見る (後半は関連イベントや作家略歴が多いため)。作家名は全文を見る
- [x] `maker` は単語単位で一致させる (filmmaker などを除外)
- [x] 一致したキーワードを `matchedKeywords` として JSON に出力し、判定理由を追えるようにする

### 説明文の取得 (`scripts/descriptions.py`)

- [x] 詳細ページから説明文を取得する (リクエスト間隔を空け、失敗しても処理を続ける)
- [x] 情報源ごとの取得成功率をログに出力する
- [x] 判定には全文を使い、公開データには冒頭の抜粋 (200 字以内) だけを載せる
- [x] 取得に失敗した日は、前回の説明文と判定結果を引き継ぐ

### 確認

- [x] ユニットテスト・lint
- [x] `uv run python -m scripts.main` で動作確認
- [x] 変更前後で掲載される展示の違いを PR に記載
