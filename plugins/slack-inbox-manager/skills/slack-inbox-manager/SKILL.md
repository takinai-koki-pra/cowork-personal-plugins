---
name: slack-inbox-manager
description: Manages Slack mentions and messages via MCP. Searches recent mentions and DMs, analyzes each to determine if a reply is needed, drafts replies for actionable messages, and sends after user approval. Learns classification rules from user feedback. Use when user says "Slack確認", "Slackメンション", "Slack返信", "Slack整理", "Slackチェック", "slack inbox", "check slack", "slack mentions", "返信すべきSlack", "未読メンション", "Slackメール処理", "DM確認".
---

# Slack Inbox Manager

Slack MCP 経由でメンションと DM を確認し、返信が必要なものにはドラフトを作成する。

**安全性**: 返信は必ずユーザーに提示し、承認を得てから送信する。無断送信は一切しない。

## Workflow

```
Task Progress:
- [ ] Step 1: ルールとプロフィールを確認
- [ ] Step 2: メンション・DM を検索
- [ ] Step 3: スレッド文脈を取得して分類
- [ ] Step 4: 返信ドラフトを作成
- [ ] Step 5: 承認後に送信
- [ ] Step 6: ルールを更新（フィードバックがあった場合）
```

### Step 1: ルールとプロフィールを確認

`data/slack-rules.json` を読む（パス: このスキルフォルダ内の `data/slack-rules.json`）。

初回は `my_slack_name` が空なので、`Slack:slack_search_users` で自分の名前を検索してプロフィールを取得する。取得したら `my_slack_name` と `my_slack_id` を `slack-rules.json` に保存する。

2回目以降は保存済みの情報を使う。

### Step 2: メンション・DM を検索

`Slack:slack_search_public_and_private` を使い、直近のメンションを検索する。

**検索クエリ例:**

```
# 自分へのメンション（直近）
@[my_slack_name]

# 期間を絞る場合
@[my_slack_name] after:yesterday
@[my_slack_name] during:this-week
```

ユーザーが期間を指定しない場合は「直近1日」をデフォルトとする。多すぎる場合は期間を短くして再検索する。

**検索結果のフィルタリング:**
- 自分が投稿したメッセージは除外
- `always_ignore` ルールに該当するチャンネル・ユーザーは除外
- 既に返信済みのスレッド（自分の投稿が末尾にある）は除外

### Step 3: スレッド文脈を取得して分類

各メンションについて `Slack:slack_read_thread` でスレッド全体を取得し、文脈を把握する。

**学習済みルールの適用（優先）:**
- `always_reply.users` / `always_reply.channels` にマッチ → 返信要
- `always_ignore.users` / `always_ignore.channels` にマッチ → スキップ
- `context_rules` の条件にマッチ → ルール通りに分類

**デフォルトの判断基準（ルールがない場合）:**

返信要:
- 自分に直接メンションしており、質問・依頼・確認がある
- アクションを求められている（レビュー・承認・回答・確認等）
- DM で返答を待っている
- クライアントや上司からの直接的な連絡

確認済み（返信不要）:
- 情報共有のみで自分のアクション不要
- 全体メンション（@here, @channel）で自分に個別の要求なし
- 自動通知（bot 投稿）
- 既にスレッド内で他のメンバーが対応済み

**分類結果をユーザーに一覧表示する:**

```
## 返信が必要なメッセージ (N件)

1. **#channel-name** — @sender (時刻)
   > メッセージの要約（1-2行）
   理由: [なぜ返信が必要か]
   ルール: [学習済みルール適用 or 内容から判断]

2. ...

## 確認済み・返信不要 (M件)

1. **#channel-name** — @sender (時刻)
   > メッセージの要約
   理由: [なぜ返信不要か]
2. ...
```

ユーザーに分類の確認を取る。修正があれば反映し、Step 6 でルールに学習させる。

### Step 4: 返信ドラフトを作成

返信要のメッセージを1件ずつ処理する:

1. スレッドの文脈を把握する
2. 適切な返信文面をドラフトする
   - `reply_preferences` の学習済みスタイルに従う
   - Slack なのでメールほど堅くない。簡潔・端的に
   - スレッドの雰囲気・トーンに合わせる
   - 必要な情報が不足している場合はユーザーに確認する
3. ドラフトをユーザーに提示する:

```
### #channel-name へのスレッド返信

元メッセージ: @sender「〇〇について確認させてください」

**ドラフト:**
> 〇〇の件、△△です。詳細は〜

送信先: #channel-name (スレッド返信)
```

4. ユーザーの承認・修正を待つ

返信要メッセージが複数ある場合、1件ずつ順番に処理する。1件ごとに確認→送信のサイクルを回す（フィードバックを次のドラフトに活かすため）。

### Step 5: 承認後に送信

ユーザーが承認したら `Slack:slack_send_message` でスレッドに返信する。

送信時は必ずスレッド返信（thread_ts を指定）にする。チャンネルへの新規投稿にはしない。

ユーザーが修正を指示した場合は修正版を再度提示し、承認を得てから送信する。

### Step 6: ルールを更新

Step 3 でユーザーが分類を修正した場合、フィードバックを `slack-rules.json` に反映する。

**更新ロジック:**

1. 「この人からは常に返信」と修正 → `always_reply.users` に追加
2. 「このチャンネルは無視」と修正 → `always_ignore.channels` に追加
3. 複雑な条件の場合 → `context_rules` に追加
4. 返信スタイルへのフィードバック → `reply_preferences` を更新
5. すべての修正を `feedback_history` に記録

Edit ツールで `data/slack-rules.json` を直接更新する。

## slack-rules.json の構造

```json
{
  "version": 1,
  "my_slack_name": "",
  "my_slack_id": "",
  "always_reply": {
    "users": [],
    "channels": []
  },
  "always_ignore": {
    "users": [],
    "channels": [],
    "bots": true
  },
  "context_rules": [],
  "reply_preferences": {
    "default_language": "ja",
    "tone": "casual-business",
    "style_notes": []
  },
  "feedback_history": []
}
```

## Error Handling

| エラー | 原因 | 対処 |
|--------|------|------|
| MCP ツール未接続 | Slack MCP が設定されていない | MCP 設定を確認 |
| 検索結果 0 件 | 期間内にメンションなし | 期間を広げて再検索 |
| スレッド読み取り失敗 | チャンネルアクセス権なし | スキップして次へ |
| 送信失敗 | チャンネル権限不足 | ユーザーに報告して手動対応を案内 |
