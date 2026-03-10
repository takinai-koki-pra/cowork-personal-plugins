---
name: review-pr
description: PRのコードレビューを行う
argument-hint: [PR番号 or URL]
---

# PR Review

$ARGUMENTS のPRをレビューしてください。

## 手順
1. `gh pr view $0 --json title,body,additions,deletions,files` でPR概要を確認
2. `gh pr diff $0` で差分を確認
3. 以下の観点でレビュー:
   - バグや論理的な誤り
   - セキュリティ上の問題
   - パフォーマンスへの影響
   - コードの可読性
4. 問題点と改善提案をまとめて報告
