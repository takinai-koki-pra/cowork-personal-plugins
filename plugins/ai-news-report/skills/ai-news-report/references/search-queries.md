# Search Queries for AI News

網羅的にAIニュースを収集するための検索クエリ集。
WebSearch で並列実行し、重複排除してからカテゴリ分類する。

## Primary Queries (必須実行)

| # | Query | 狙い |
|---|-------|------|
| 1 | `AI news this week {year}` | 英語圏の総合AI ニュース |
| 2 | `AI ニュース 今週 {year}年` | 日本語の総合AIニュース |
| 3 | `LLM new model release {year}` | 新モデルリリース |
| 4 | `AI agent framework tool {year}` | エージェント系の動向 |
| 5 | `generative AI business enterprise {year}` | ビジネス・導入事例 |
| 6 | `AI regulation policy governance {year}` | 規制・ガバナンス動向 |

## Secondary Queries (必要に応じて追加)

| # | Query | 狙い |
|---|-------|------|
| 7 | `AI image video generation {year}` | マルチモーダル生成系 |
| 8 | `AI funding startup acquisition {year}` | 資金調達・M&A |
| 9 | `AI research paper breakthrough {year}` | 研究・論文 |
| 10 | `AI open source release {year}` | OSS リリース |

## Query Construction Rules

- `{year}` は実行時の年（例: 2026）に置換する
- Primary 6本は必ず並列実行する
- Secondary は Primary の結果が薄いカテゴリを補強するために使う
- 同じニュースが複数クエリでヒットするのは正常。重複排除で対応する
