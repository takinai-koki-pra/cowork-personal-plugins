---
name: outlook-mail-manager
description: Manages Outlook inbox via COM automation. Fetches inbox emails, analyzes each to determine if a reply is needed, drafts replies for actionable emails, and archives the rest (with user confirmation). Also creates meeting invitation drafts. Learns classification rules over time from user feedback. Supports Inbox Zero workflow. Use when user says "メール処理", "メール整理", "受信トレイ整理", "inbox zero", "メールチェック", "返信ドラフト作って", "メールをアーカイブ", "インビテーション作成", "会議招集", "manage inbox", "process emails", "check my email", "draft replies", "create meeting".
---

# Outlook Mail Manager

Outlook COM 経由で受信トレイを処理する。メールを取得し、返信が必要なものにはドラフトを作成、それ以外はアーカイブする。会議招集の下書き作成にも対応。

**安全性**: このスキルはメールや招集を送信しない。すべて `.Save()` のみ。`.Send()` は一切呼ばない。ユーザーが Outlook で確認・編集してから手動で送信する。

**初回セットアップ**: `mail-rules.json` が未設定の場合、`outlook-mail-setup` スキルを先に実行する。「メールセットアップ」で呼び出し可能。

**前提**: pywin32 が必要。未インストールなら `pip install pywin32` を実行する。

## Workflow

```
Task Progress:
- [ ] Step 0: フォローアップ推奨チェック
- [ ] Step 1: 分類ルールを読み込む
- [ ] Step 2: 受信トレイのメールを取得
- [ ] Step 3: メールを分類（返信要 / アーカイブ）
- [ ] Step 4: アーカイブ対象を確認・実行
- [ ] Step 5: 返信ドラフトを作成
- [ ] Step 6: 分類ルールを更新（フィードバックがあった場合）
```

### Step 0: フォローアップ推奨チェック

送信済みメールのうち、返信が来ていないものを検出し、フォローアップが必要かを判断する。

**実行:**

まず Step 1 で `mail-rules.json` を読み込み、`always_archive.domains` と `my_email` のドメインを取得してから以下を実行する。

```bash
python ~/.claude/skills/outlook-mail-manager/scripts/outlook_mail.py \
  --mode follow-up-check \
  --days 14 \
  --body-length 500 \
  --exclude-domains <always_archive.domains をスペース区切りで列挙> \
  --exclude-internal <my_email のドメイン部分>
```

- `--exclude-domains`: `mail-rules.json` の `always_archive.domains` をすべて渡す（システムメール除外）
- `--exclude-internal`: `my_email` の `@` 以降（社内メール除外）
- `--days`: `mail-rules.json` の `follow_up.days_threshold`（未設定時は 14）

**分類基準:**

スクリプトは未返信メールの生データを返す。各メールの本文を読み、以下の基準で分類する。

返信待ち（フォローアップ推奨）:
- 質問をしている（〜でしょうか、〜ですか、いかがでしょうか）
- 日程候補を提案している
- 依頼・確認を求めている（ご確認ください、ご検討ください）
- 提案書・見積もりを送付し、相手の判断を待っている
- アクションを求めている

返信不要（スキップ）:
- 了承・受領連絡（承知いたしました、ありがとうございました）
- 情報共有のみ（FYI、資料共有の自動通知）
- クロージングメッセージ（「よろしくお願いいたします」で終わり、相手にアクション不要）
- 相手にアクションを求めていない

**表示フォーマット:**

```
## フォローアップ推奨 (N件)

1. **[件名]** — 宛先 (送信日, N日前)
   要約: [何を依頼/質問したか1行で]
   推奨: [リマインドメール / 待ち継続 / 電話フォロー]

## 返信不要の送信メール (M件, スキップ)
- [件名] — 宛先 (N日前)
- ...
```

ユーザーがフォローアップを希望した場合:
- 送信済みメールの `entry_id` を使って `--mode draft-reply` でリマインドドラフトを作成
- Step 5a の日程調整フローも利用可能

フォローアップ推奨が0件の場合は「フォローアップ推奨なし」と表示して Step 1 へ進む。

### Step 1: 分類ルールを読み込む

`data/mail-rules.json` を読む（パス: `~/.claude/skills/outlook-mail-manager/data/mail-rules.json`）。

**ファイルが存在しないか、`my_email` が空の場合:**
ユーザーに `outlook-mail-setup` スキルの実行を促す。「メールセットアップ」で呼び出せる。セットアップなしでも基本的な処理は可能だが、分類精度・返信文体の品質が下がる。

このファイルにはユーザーのフィードバックから学習した分類ルールが蓄積されている。Step 3 の分類でこのルールを優先的に適用する。

### Step 2: 受信トレイのメールを取得

```bash
python ~/.claude/skills/outlook-mail-manager/scripts/outlook_mail.py --mode fetch
```

出力は JSON で、各メールの `entry_id`・`item_type`・`subject`・`sender_name`・`sender_email`・`body`・`received` 等を含む。

**取得対象**: 通常のメール（`item_type: "mail"`）に加え、会議招集・キャンセル・応答（`item_type: "meeting"`）も取得する。会議アイテムには `message_class` フィールド（`IPM.Schedule.Meeting.Request` / `.Canceled` / `.Resp.Pos` 等）が付与される。会議関連アイテムは通常すべてアーカイブ候補として扱う。

メールが多い場合は `--limit 20` で件数を絞る。本文が長い場合は `--body-length 500` で短縮できる。

### Step 3: メールを分類

まず `mail-rules.json` の学習済みルールでマッチするものを適用し、マッチしないメールは内容から判断する。

**学習済みルールの適用（優先）:**
- `always_reply.senders` / `always_reply.domains` にマッチ → 返信要
- `always_archive.senders` / `always_archive.domains` にマッチ → アーカイブ
- `context_rules` の条件にマッチ → ルール通りに分類

**デフォルトの判断基準（ルールがない場合）:**

返信要:
- To に自分（`my_email`）が入っており、質問・依頼・確認がある
- アクションを求められている（承認・レビュー・回答等）
- 会議調整やスケジュール確認
- クライアントや上司からの直接的なコミュニケーション

アーカイブ:
- 自動通知・システムメール（ニュースレター、アラート等）
- CC で入っているだけで自分のアクション不要
- 完了済みスレッドの続報
- 広報・全社通知

分類結果をユーザーに一覧表示する：

```
## 返信が必要なメール (N件)

1. **[件名]** — 送信者 (受信日時)
   理由: [なぜ返信が必要か1行で]
   ルール: [学習済みルール適用 or 内容から判断]

2. ...

## アーカイブ候補 (M件)

1. **[件名]** — 送信者 (受信日時)
   理由: [なぜアーカイブか1行で]
2. ...
```

ユーザーに分類の確認を取る。修正があれば反映し、Step 6 でルールに反映する。

### Step 4: アーカイブ対象を確認・実行

アーカイブ対象メールの一覧を再度ユーザーに提示し、確認を取る。

確認が取れたら：

```bash
python ~/.claude/skills/outlook-mail-manager/scripts/outlook_mail.py \
  --mode archive \
  --entry-ids "<EntryID1>" "<EntryID2>" ...
```

アーカイブ操作は「既読にする」+「Archive フォルダへ移動」の2つを行う。

### Step 5: 返信ドラフトを作成

返信要のメールを1件ずつ処理する：

1. メール本文の要点をまとめる
   - `body`（最新メッセージ）だけでなく、`chain`（過去のやり取り）も必ず読む
   - チェーンの文脈を踏まえて、話の流れに沿った返信を書く
   - `chain` が空の場合は `body` のみで判断する
2. 適切な返信文面をドラフトする
   - `reply_preferences.writing_style` の学習済み文体パターンに従う
   - 社外メール: `writing_style.external_greeting` のパターンを使う
     - 未設定時のデフォルト: `[宛名]様\n\nお世話になっております。[self_introduction]。`
   - 社内メール: `writing_style.internal_greeting` のパターンを使う
     - 未設定時のデフォルト: `[宛名]さん\n\nお疲れ様です。[signature_name]です。`
   - 署名は `reply_preferences.signature_name` を使う
   - 社内/社外の判定: 送信者のドメインと `my_email` のドメインを比較
   - 簡潔・端的に。不要な前置きは省く
   - 元メールの文脈・トーンに合わせる
   - 必要な情報が不足している場合はユーザーに確認する
3. Reply vs ReplyAll を判断する
   - 元メールに複数の宛先（To/CC）がいる場合 → `--reply-all` を使う
   - 送信者のみへの返信で十分な場合 → `--reply-all` なし
4. ドラフト文面をユーザーに提示し、確認を取る
5. 承認されたら Outlook ドラフトとして保存する：

```bash
python ~/.claude/skills/outlook-mail-manager/scripts/outlook_mail.py \
  --mode draft-reply \
  --entry-id "<EntryID>" \
  --body "返信本文テキスト" \
  --reply-all
```

ドラフトは Outlook の「下書き」フォルダに保存される。送信はしない。`--reply-all` は全員返信が必要な場合に付ける。

返信要メールが複数ある場合、1件ずつ順番に処理する。1件ごとに確認→保存のサイクルを回すこと（途中でのフィードバックを次のドラフトに活かすため）。

### Step 5a: 日程調整が必要な返信 — 空き時間を検索して候補を提案

メールの内容に「日程調整」「打ち合わせ日程」「ご都合」等のキーワードがある場合、または返信の中で候補日時を提案する必要がある場合、**outlook-free-slot-finder スキル**のワークフローに従って空き時間を検索する。

**手順:**

1. メール文脈から所要時間・参加者（社内メンバーが含まれるか）・オンサイト/オンラインを推定
2. 空き時間を検索（自分のみ、または `--shared-emails` で社内メンバーを含む）

```bash
# 自分のみ
python ~/.claude/skills/outlook-calendar/scripts/outlook_calendar.py \
  --mode free-slots --start <今日> --end <2週間後> --min-duration 60

# 社内メンバーも含む
python ~/.claude/skills/outlook-calendar/scripts/outlook_calendar.py \
  --mode free-slots --start <今日> --end <2週間後> --min-duration 60 \
  --shared-emails user@example.com
```

3. 候補をフィルタリング（翌営業日以降、午前午後バランス、3〜5候補）
   **重要**: free-slots が返した有効な空き枠を主観的に間引かないこと。詳細は outlook-free-slot-finder スキルの SKILL.md「禁止事項」を参照。
4. `reply_preferences.writing_style` の日程提示フォーマットで返信ドラフトに組み込む

詳細なフィルタリングルール・提案フォーマットは outlook-free-slot-finder スキルの SKILL.md を参照。

### Step 5b: 会議招集ドラフトを作成（必要な場合）

メール処理中に日程確定の返信があった場合、ユーザーに会議招集の作成を提案する。

```bash
python ~/.claude/skills/outlook-mail-manager/scripts/outlook_mail.py \
  --mode draft-meeting \
  --subject "キョウデン様-pra）お打ち合わせ" \
  --start "2026-03-11 11:30" \
  --end "2026-03-11 12:30" \
  --attendees a@example.com b@example.com \
  --body "本文テキスト" \
  --online-meeting
```

**パラメータ:**
- `--subject`: 会議名。**かっこは全角 `）` を使う**（例: `キョウデン様-pra）お打ち合わせ`）
- `--start` / `--end`: 開始・終了日時（`YYYY-MM-DD HH:MM` 形式）
- `--attendees`: 必須出席者のメールアドレス（スペース区切り）
- `--optional-attendees`: 任意出席者のメールアドレス（スペース区切り）
- `--location`: 会場（オプション）
- `--body`: 本文（オプション）
- `--online-meeting`: Outlook UI で会議を開く（Teams を手動で ON にして送信してもらう）

**Teams 会議について:**
New Outlook は COM API の `IsOnlineMeeting` を無視するため、`--online-meeting` は `.Display()` で UI 表示のみ行う。場所欄に「⚠ Teams会議をオンにしてください（ドラフト）」が自動挿入され、Teams トグルを ON にすると Teams 会議情報で上書きされて消える。

**件名の命名規則:**
- 社外クライアントとの会議: `[クライアント名]様-pra）[用件]`
- かっこは必ず全角 `）` を使用

### Step 6: 分類ルールを更新

Step 3 でユーザーが分類を修正した場合、そのフィードバックを `mail-rules.json` に反映する。

**更新ロジック:**

1. ユーザーが「この送信者は常に返信」と修正した場合:
   - `always_reply.senders` にメールアドレスを追加

2. ユーザーが「このドメインは常にアーカイブ」と修正した場合:
   - `always_archive.domains` にドメインを追加

3. より複雑な条件（「このプロジェクトの件名なら返信」等）の場合:
   - `context_rules` に条件・アクション・理由を追加

4. 返信スタイルについてフィードバックがあった場合:
   - `reply_preferences` を更新

5. すべての修正を `feedback_history` に記録する:
   ```json
   {
     "date": "2026-02-27",
     "email_subject": "件名",
     "original_action": "archive",
     "corrected_action": "reply",
     "reason": "このクライアントには常に返信する",
     "rule_added": "always_reply.domains += example.com"
   }
   ```

Edit ツールで `~/.claude/skills/outlook-mail-manager/data/mail-rules.json` を直接更新する。

## mail-rules.json の構造

```json
{
  "version": 1,
  "my_email": "user@company.com",
  "always_reply": {
    "senders": ["boss@example.com"],
    "domains": ["important-client.co.jp"],
    "subject_keywords": ["至急", "urgent"]
  },
  "always_archive": {
    "senders": ["noreply@service.com"],
    "domains": ["newsletter.example.com"],
    "subject_keywords": ["[自動通知]", "[Weekly Digest]"]
  },
  "context_rules": [
    {
      "condition": "件名に 'プロジェクトX' を含み、To に自分がいる",
      "action": "reply",
      "reason": "進行中のプロジェクトで自分が担当"
    }
  ],
  "reply_preferences": {
    "default_language": "ja",
    "tone": "business-formal",
    "signature_style": "brief",
    "self_introduction": "[会社名][名前]です",
    "signature_name": "[名前]",
    "writing_style": {
      "external_greeting": "[宛名]様\\n\\nお世話になっております。[self_introduction]。",
      "internal_greeting": "[宛名]さん\\n\\nお疲れ様です。[signature_name]です。",
      "closings": ["よろしくお願いいたします。"],
      "notes": ["outlook-mail-setup で自動生成。手動編集も可能"]
    }
  },
  "feedback_history": []
}
```

## Error Handling

| エラー | 原因 | 対処 |
|--------|------|------|
| PYWIN32_NOT_INSTALLED | pywin32 未インストール | `pip install pywin32` |
| COM_CONNECTION_FAILED | Outlook 未起動/未設定 | Outlook を起動してリトライ |
| ARCHIVE_FOLDER_NOT_FOUND | Archive フォルダが存在しない | Outlook で「Archive」フォルダを手動作成 |
| ITEM_NOT_FOUND | EntryID のメールが見つからない | メールが既に移動/削除されている可能性。再 fetch する |
| MEETING_DRAFT_FAILED | 会議ドラフト作成失敗 | パラメータ（日時形式等）を確認してリトライ |
| INVALID_DATETIME | 日時形式が不正 | `YYYY-MM-DD HH:MM` 形式で指定 |

## Notes

- `--body` に渡すテキストはプレーンテキスト。スクリプト内部で HTMLBody に変換する（`<div>` で囲み、Calibri 11pt / line-height:1.0 を指定）。
- EntryID は Outlook セッション内で有効。Outlook を再起動すると変わる可能性があるため、fetch → 操作は同一セッション内で完結させる。
- Archive フォルダは各ストアのトップレベルフォルダから「Archive」「アーカイブ」名で検索する（`GetDefaultFolder(25)` は RSS フィードを返すため使用しない）。
