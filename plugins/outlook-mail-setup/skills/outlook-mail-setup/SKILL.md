---
name: outlook-mail-setup
description: >-
  Outlook メール管理の初期セットアップ。ユーザーの送信履歴・アーカイブ履歴を分析し、
  分類ルールと文体パターンを含む mail-rules.json を自動生成する。
  outlook-mail-manager スキルも自動デプロイするため、このスキルだけで完結する。
  Use when user says "メールセットアップ", "mail setup", "メール設定",
  "outlook-mail-manager セットアップ", "メールルール生成",
  "mail-rules 作成", "メール処理の初期設定", "setup outlook mail".
compatibility: Requires Windows with Microsoft Outlook installed. Python 3.10+ with pywin32 package.
allowed-tools: "Bash(*), Read, Edit, Write, AskUserQuestion"
metadata:
  author: TakinaiKoki
  version: 0.2.0
  category: workflow-automation
  tags: [outlook, email, setup, onboarding, com, windows]
---

# Outlook Mail Setup

outlook-mail-manager の初期セットアップスキル。**このスキル1つで完結する。**

1. outlook-mail-manager スキルを自動デプロイ
2. ユーザーの Outlook 送信履歴を分析
3. 分類ルールと文体パターンを含む `mail-rules.json` を自動生成

**1回実行すれば完了**。以降は outlook-mail-manager が生成された設定を使って日常のメール処理を行う。

**安全性**: メールの送信は一切行わない。読み取り専用の分析のみ。

**前提**: pywin32 が必要。未インストールなら `pip install pywin32` を実行する。

## Workflow

```
Task Progress:
- [ ] Step 0: outlook-mail-manager をデプロイする
- [ ] Step 1: ユーザー情報を収集する
- [ ] Step 2: 送信履歴・アーカイブ履歴を取得する
- [ ] Step 3: 分類ルールを生成する
- [ ] Step 4: 文体パターンを分析する
- [ ] Step 5: mail-rules.json を生成・保存する
```

### Step 0: outlook-mail-manager をデプロイする

`~/.claude/skills/outlook-mail-manager/` が存在しない場合、自動でデプロイする。
既に存在する場合はスキップ（既存の `data/mail-rules.json` を保護するため）。

**デプロイ手順:**

1. ディレクトリ構造を作成:

```bash
mkdir -p ~/.claude/skills/outlook-mail-manager/scripts
mkdir -p ~/.claude/skills/outlook-mail-manager/data
```

2. SKILL.md をコピー:

```bash
cp ~/.claude/skills/outlook-mail-setup/references/manager-skill.md \
   ~/.claude/skills/outlook-mail-manager/SKILL.md
```

3. スクリプトをコピー:

```bash
cp ~/.claude/skills/outlook-mail-setup/scripts/outlook_mail.py \
   ~/.claude/skills/outlook-mail-manager/scripts/
cp ~/.claude/skills/outlook-mail-setup/scripts/analyze_history.py \
   ~/.claude/skills/outlook-mail-manager/scripts/
```

**デプロイ確認**: `ls ~/.claude/skills/outlook-mail-manager/` で SKILL.md, scripts/, data/ が揃っていることを確認する。

### Step 1: ユーザー情報を収集する

AskUserQuestion で以下を確認する：

- メールアドレス（例: `yamada.taro@company.com`）
- 会社名（例: `pragmateches`）— 社外メールの挨拶で使う
- 名前（例: `山田`）— 署名・挨拶で使う
- メールの主な言語（日本語 / English / 両方）

収集した情報を変数として保持：
- `user_email`: メールアドレス
- `user_company`: 会社名
- `user_name`: 名前
- `user_domain`: メールアドレスのドメイン部分（自動抽出。社内/社外判定に使用）
- `user_language`: 主言語

### Step 2: 送信履歴・アーカイブ履歴を取得する

**2a: 分類パターン分析（メタデータのみ）**

```bash
python ~/.claude/skills/outlook-mail-setup/scripts/analyze_history.py \
  --months 3 \
  --limit 500 \
  --my-email "<user_email>"
```

出力の `suggested_rules` から分類ルール候補を取得する。

**2b: 文体分析用の送信メール本文取得**

```bash
python ~/.claude/skills/outlook-mail-setup/scripts/analyze_history.py \
  --months 3 \
  --sent-limit 100 \
  --limit 0 \
  --my-email "<user_email>" \
  --include-body \
  --body-length 1500
```

`--limit 0` でアーカイブ取得をスキップし、送信メールの本文のみを取得する。

出力の `sent_items_with_body` に各メールの `body`・`recipients`・`recipient_domains` 等が含まれる。

### Step 3: 分類ルールを生成する

Step 2a の結果を基に `always_reply`・`always_archive`・`context_rules` を構築する。

**ルール生成ロジック:**

1. `suggested_rules.reply_domains` → `always_reply.domains`
2. `suggested_rules.archive_only_domains` → `always_archive.domains`
3. `suggested_rules.frequent_archive_senders` → `always_archive.senders`
4. `archive_summary.common_subject_prefixes` で高頻度のもの → `always_archive.subject_keywords` 候補
5. 送信が多くアーカイブも多いドメイン → `context_rules` で To/CC 条件分岐

**ユーザードメイン (`user_domain`) の扱い:**
- 自社ドメインからのメールは社内メール。分類ルールには含めない
- 自社ドメイン以外で送信先上位のドメインは主要クライアント候補

分類結果をユーザーに一覧表示し、修正を受け付ける。

### Step 4: 文体パターンを分析する

Step 2b で取得した送信メール本文（50〜100件）を分析し、文体パターンを抽出する。

**社外/社内の分類:**
- `recipient_domains` に `user_domain` と異なるドメインが含まれる → 社外メール
- `recipient_domains` が `user_domain` のみ → 社内メール

**抽出対象:**

| フィールド | 分析方法 |
|-----------|---------|
| `external_greeting` | 社外メール冒頭の定型パターン（「お世話になっております」等） |
| `external_greeting_multiple` | 複数宛先時の挨拶パターン |
| `internal_greeting` | 社内メール冒頭の定型パターン（「お疲れ様です」等） |
| `internal_casual` | カジュアルな社内メールパターン |
| `common_acknowledgments` | 「ありがとうございます」系の表現バリエーション |
| `meeting_thanks` | 会議後のお礼表現 |
| `apology_late_reply` | 返信遅延の謝罪表現 |
| `understood` | 了解表現（「承知いたしました」等） |
| `schedule_proposal` | 日程提案の導入フレーズ |
| `schedule_format_onsite` | オンサイト会議の日程フォーマット |
| `schedule_format_online` | オンライン会議の日程フォーマット |
| `schedule_fallback` | 日程が合わない場合のフォールバック文 |
| `document_sharing` | 資料共有時の表現 |
| `closings` | 締めの挨拶バリエーション |
| `polite_request` | 丁寧な依頼表現 |
| `notes` | 文体の特徴メモ（簡潔志向、敬語レベル等） |

**分析の進め方:**

1. 送信メールを社外・社内に分類
2. 各グループから冒頭数行・末尾数行を重点的に分析
3. 出現頻度の高いフレーズを抽出し `writing_style` の各フィールドにマッピング
4. トーン判定: 「いたします/申し上げます」の頻度 → `business-formal` / `business-casual`
5. 署名パターン: メール末尾の署名形式を検出

**検出できなかったフィールドの扱い:**
- `schedule_format_*` 系は送信履歴に日程調整メールがない場合、デフォルトテンプレートを設定:
  - `schedule_format_onsite`: `【オンサイト（ご訪問）】\n・[月]月[日]日（[曜]）[HH:MM]〜[HH:MM]`
  - `schedule_format_online`: `【オンライン】\n・[月]月[日]日（[曜]）[HH:MM]〜[HH:MM]`
- その他の未検出フィールドは空配列 `[]` にし、`notes` に「未検出のため手動追加推奨」と記載

**言語が English の場合:**
- greeting: `Dear [Name],` / `Hi [Name],`
- closing: `Best regards,` / `Kind regards,`
- 英語ビジネスメールのパターンを抽出

**抽出結果をユーザーに提示し確認を取る。**

### Step 5: mail-rules.json を生成・保存する

Step 1〜4 の結果を統合して完全な `mail-rules.json` を生成する。

**生成する JSON 構造:**

```json
{
  "version": 1,
  "my_email": "<user_email>",
  "always_reply": {
    "senders": [],
    "domains": ["<Step 3>"],
    "subject_keywords": ["至急", "urgent"]
  },
  "always_archive": {
    "senders": ["<Step 3>"],
    "domains": ["<Step 3>"],
    "subject_keywords": ["<Step 3>"]
  },
  "context_rules": [],
  "reply_preferences": {
    "default_language": "<user_language>",
    "tone": "<Step 4 で判定>",
    "signature_style": "<Step 4 で判定>",
    "self_introduction": "<user_company><user_name>です",
    "signature_name": "<user_name>",
    "writing_style": {
      "external_greeting": "<Step 4>",
      "internal_greeting": "<Step 4>",
      "closings": ["<Step 4>"],
      "notes": ["<Step 4>"]
    }
  },
  "feedback_history": [
    {
      "date": "<today>",
      "type": "initial_analysis",
      "period": "<分析期間>",
      "sent_analyzed": "<件数>",
      "archived_analyzed": "<件数>",
      "note": "outlook-mail-setup スキルで初期ルールを自動生成"
    }
  ]
}
```

生成内容をユーザーに提示し確認を取る。修正があれば反映する。

**保存先:**

```
~/.claude/skills/outlook-mail-manager/data/mail-rules.json
```

既存ファイルがある場合は上書き前にバックアップ（`mail-rules.backup.<timestamp>.json`）を作成する。

Write ツールで保存する。

**完了メッセージ:**

```
セットアップが完了しました。

outlook-mail-manager スキルをデプロイし、mail-rules.json を生成しました。
「メール処理」「inbox zero」等で呼び出せます。
使っていく中でルールの修正があれば、outlook-mail-manager が自動で
feedback_history に記録し、ルールを更新していきます。
```

## 共有方法

このスキルを他のユーザーに共有する場合:

```
outlook-mail-setup/
  SKILL.md              ← このファイル
  scripts/
    analyze_history.py  ← 送信履歴分析スクリプト
    outlook_mail.py     ← メール操作スクリプト
  references/
    manager-skill.md    ← outlook-mail-manager の SKILL.md テンプレート
```

共有先のユーザーは `~/.claude/skills/outlook-mail-setup/` にこのフォルダを配置し、
「メールセットアップ」を実行するだけで `outlook-mail-manager` が自動デプロイされる。

## Error Handling

| エラー | 原因 | 対処 |
|--------|------|------|
| PYWIN32_NOT_INSTALLED | pywin32 未インストール | `pip install pywin32` |
| COM_CONNECTION_FAILED | Outlook 未起動/未設定 | Outlook を起動してリトライ |
| SENT_ITEMS_EMPTY | 送信済みアイテムが空 | `--months` を増やしてリトライ |
| STYLE_ANALYSIS_INSUFFICIENT | 文体分析に十分なメールがない（10件未満） | `--months` を増やすか手動でスタイル入力 |

## Notes

- このスキルは1回実行するだけでよい。日常のメール処理は outlook-mail-manager が行う
- 分析対象は直近3ヶ月がデフォルト。メール履歴が少ない場合は `--months 6` で期間を広げる
- 文体分析は送信メール本文を Claude が読み取る。機密情報への配慮が必要な場合はユーザーに事前説明する
- 生成された `mail-rules.json` はいつでも手動編集可能
- Step 0 は既にデプロイ済みの場合スキップされる（既存設定を保護）
