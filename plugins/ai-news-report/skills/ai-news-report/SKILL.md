---
name: ai-news-report
description: |
  Searches the web for AI-related news from the past week and generates a categorized Obsidian markdown report in 00_Inbox/. Covers LLM releases, AI agents, multimodal generation, business adoption, regulation, and research. Use when user says "AIニュース", "AI news", "週次AIレポート", "AI news report", "今週のAIニュース", "AIニュースまとめ".
---

# AI News Report Workflow

直近1週間のAI関連ニュースを Web 検索で収集し、カテゴリ別レポートを生成する。

## Step 1: Search (並列実行)

[references/search-queries.md](references/search-queries.md) のクエリ集を参照し、Primary Queries 6本を WebSearch で**並列実行**する。`{year}` は現在の年に置換する。

結果が薄いカテゴリがあれば Secondary Queries で補強する。

## Step 2: Deduplicate & Categorize

検索結果を以下のカテゴリに分類する。1つのニュースは最も適切な1カテゴリにのみ配置する。

| カテゴリ | 内容 |
|---|---|
| LLM・基盤モデル | 新モデルリリース、ベンチマーク、アーキテクチャ |
| AIエージェント | エージェントフレームワーク、自律AI、ツール連携 |
| 画像・動画・音声生成 | マルチモーダル生成、拡散モデル |
| ビジネス・プロダクト | 企業導入、新サービス、資金調達、M&A |
| 規制・ガバナンス | 法規制、安全性、倫理、政策 |
| 研究・その他 | 論文、OSS、その他注目トピック |

**重複排除ルール:**
- 同じニュースが複数ソースでヒットした場合、最も詳細なソースを採用する
- カテゴリあたり3〜7件を目安にする。多すぎる場合はインパクトの大きいものを優先する

## Step 3: Write Report

以下のテンプレートで Obsidian ノートを生成する。

```markdown
---
tags:
  - ai-news
  - weekly-report
created: {today}
period: {week_start} 〜 {week_end}
---

# AI Weekly Report: {month}/{start_day} 〜 {month}/{end_day}

## Summary

今週の注目トピックを3行以内で要約する。

## LLM・基盤モデル

- **[ニュースタイトル](URL)** — 2-3行の要約。何が起きたか、なぜ重要か。

## AIエージェント

- **[ニュースタイトル](URL)** — 要約。

## 画像・動画・音声生成

- **[ニュースタイトル](URL)** — 要約。

## ビジネス・プロダクト

- **[ニュースタイトル](URL)** — 要約。

## 規制・ガバナンス

- **[ニュースタイトル](URL)** — 要約。

## 研究・その他

- **[ニュースタイトル](URL)** — 要約。
```

**テンプレートルール:**
- `{today}`: YYYY-MM-DD 形式（例: 2026-02-27）
- `{week_start}` / `{week_end}`: 対象期間の開始日・終了日（YYYY-MM-DD）
- `{month}/{start_day}`: 見出し用の短い日付表記
- 該当ニュースがないカテゴリは**セクションごと省略**する
- 各ニュースの要約は日本語で書く
- ソース URL は必ずリンクとして含める

## Step 4: Save

ファイル名: `AI-Weekly-{week_end}.md`（例: `AI-Weekly-2026-02-27.md`）
保存先: `00_Inbox/`

Write ツールで保存し、完了を報告する。
