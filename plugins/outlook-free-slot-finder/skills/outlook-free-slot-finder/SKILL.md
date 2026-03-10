---
name: outlook-free-slot-finder
description: >-
  Outlook カレンダーから空き時間を検索し、会議の候補日時を提案する。
  ユーザーが日時を選んだら Outlook に会議招集ドラフトを作成するところまで対応する。
  自分のスケジュールだけでなく、社内メンバーのカレンダーも COM 経由で参照し、
  全員の共通空き時間を算出できる。日程調整メールの候補提案や会議設定に使う。
  Use when user says "空き時間を探して", "日程調整", "会議調整", "空きスロット",
  "スケジュール調整", "候補日時", "打ち合わせセットして", "ミーティングをセットして",
  "会議を入れて", "打ち合わせを入れて", "MTGセット", "free slot", "find available time",
  "schedule meeting", "when are we both free", "set up a meeting".
  Do NOT use for general calendar viewing (use outlook-calendar) or
  email processing (use outlook-mail-manager).
compatibility: Requires Windows with Microsoft Outlook installed. Python 3.10+ with pywin32 package.
allowed-tools: "Bash(python:*)"
metadata:
  author: TakinaiKoki
  version: 0.2.0
  category: workflow-automation
  tags: [outlook, calendar, scheduling, free-slots, com, windows]
---

# Free Slot Finder

Outlook COM 経由で自分（＋他メンバー）のカレンダーから空き時間を検索し、会議の候補日時を提案する。ユーザーが日時を決めたら、会議招集ドラフトの作成まで一気通貫で対応する。

**前提**: pywin32 が必要。未インストールなら `pip install pywin32` を実行する。

## Workflow

```
Task Progress:
- [ ] Step 1: 要件を確認する（参加者・期間・時間）
- [ ] Step 2: 空き時間を検索する
- [ ] Step 3: 候補日時を提案する
- [ ] Step 4: 会議招集ドラフトを作成する
```

### Step 1: 要件を AskUserQuestion で確認する

ユーザーのリクエストに含まれる情報を抽出し、**不足している項目を AskUserQuestion でまとめて確認する**。すでにユーザーが明示した項目はスキップしてよい。

**確認する4項目:**

1. **社内の調整先メンバー**（`header: "参加者"`）
   - 自分のみか、社内メンバーを含むか
   - 含む場合は名前またはメールアドレスを入力してもらう（`--shared-emails` に使う）
   - options: `["自分のみ", "社内メンバーも含む"]`
   - 「社内メンバーも含む」が選ばれたら、テキスト入力で名前を取得

2. **調整期間**（`header: "期間"`）
   - options: `["直近2週間（Recommended）", "来週", "直近1ヶ月"]`
   - デフォルト: 直近2週間（翌営業日〜14日後）

3. **所要時間**（`header: "所要時間"`）
   - options: `["60分（Recommended）", "30分", "90分", "120分"]`

4. **形式**（`header: "形式"`）
   - options: `["オンライン（Recommended）", "オンサイト（訪問）"]`
   - **オンサイトの場合**: 移動時間を考慮して前後30分を追加確保する
     → `--min-duration` に所要時間＋60分を渡し、提案時に前後30分を移動枠として明示する

**AskUserQuestion の例（不足が複数ある場合にまとめて聞く）:**

```
questions:
  - question: "社内で調整が必要なメンバーはいますか？"
    header: "参加者"
    options:
      - label: "自分のみ"
        description: "自分のスケジュールだけで空き時間を検索"
      - label: "社内メンバーも含む"
        description: "指定メンバーのカレンダーも参照して共通空き時間を算出"
  - question: "どのくらいの期間で探しますか？"
    header: "期間"
    options:
      - label: "直近2週間 (Recommended)"
        description: "翌営業日から14日間"
      - label: "来週"
        description: "来週月曜〜金曜"
      - label: "直近1ヶ月"
        description: "翌営業日から30日間"
  - question: "会議の所要時間は？"
    header: "所要時間"
    options:
      - label: "60分 (Recommended)"
        description: "標準的な打ち合わせ"
      - label: "30分"
        description: "短いミーティング・確認"
      - label: "90分"
        description: "ワークショップ・レビュー"
      - label: "120分"
        description: "長時間の議論・セッション"
  - question: "オンラインですか？オンサイト（訪問）ですか？"
    header: "形式"
    options:
      - label: "オンライン (Recommended)"
        description: "Teams / Zoom 等のオンライン会議"
      - label: "オンサイト（訪問）"
        description: "前後30分の移動時間を追加確保して検索"
```

「社内メンバーも含む」が選択された場合、追加で名前を聞く：

```
questions:
  - question: "調整するメンバーの名前を教えてください（例: 堀内、田中）"
    header: "メンバー"
    options:
      - label: "(テキスト入力)"
        description: "名前またはメールアドレスを入力"
```

**オンサイト時の時間計算:**
- ユーザーが「60分・オンサイト」を選んだ場合:
  - `--min-duration 120`（60分 + 前後30分 = 120分の連続空きが必要）
  - 提案時は移動時間を含めた表記にする:
    ```
    【オンサイト（ご訪問）】
    ・3月5日（水）10:00〜11:00（移動含む 09:30〜11:30）
    ```

### Step 2: 空き時間を検索する

Step 1 の回答をもとにコマンドを組み立てる。

**`--min-duration` の決定ロジック:**
- オンライン → ユーザーが選んだ所要時間をそのまま使う
- オンサイト → 所要時間 + 60分（前後30分の移動時間）

```bash
python ~/.claude/skills/outlook-calendar/scripts/outlook_calendar.py \
  --mode free-slots \
  --start YYYY-MM-DD \
  --end YYYY-MM-DD \
  --min-duration <所要時間 or 所要時間+60> \
  --business-start 09:00 \
  --business-end 18:00 \
  --shared-emails <メンバー1> <メンバー2>   # 社内メンバーがいる場合のみ
```

- `--shared-emails` にはメールアドレスまたは表示名（例: `堀内`）を指定できる
- 同一 Exchange テナント内のユーザーであれば名前だけで解決可能
- 複数人の場合はスペース区切りで列挙する
- スクリプトは自分＋全指定メンバーの予定をマージし、全員が空いている時間帯のみを返す

**出力 JSON の構造:**

```json
{
  "status": "ok",
  "mode": "free-slots",
  "range": {"start": "2026-03-02", "end": "2026-03-14"},
  "business_hours": {"start": "09:00", "end": "18:00"},
  "min_duration_minutes": 60,
  "slots": [
    {
      "date": "2026-03-04",
      "start": "2026-03-04T10:00:00",
      "end": "2026-03-04T12:00:00",
      "duration_minutes": 120
    }
  ],
  "shared_calendars": [
    {
      "identifier": "堀内",
      "resolved_name": "Horiuchi_Kentaro",
      "resolved_email": "horiuchi.kentaro@pragmateches.com",
      "status": "ok",
      "items_count": 42
    }
  ]
}
```

`shared_calendars` で各メンバーの解決状況を確認する。`status: "error"` のメンバーがいれば、その旨をユーザーに伝える。

### Step 3: 候補日時を提案する

取得した空き時間から候補を絞り込む：

**フィルタリングルール:**
- 直近すぎない（翌営業日以降）
- 午前・午後のバランスが取れた 3〜5 候補を選ぶ
- 社外クライアントとの場合: 10:00〜17:00 の範囲が好ましい
- 月曜午前・金曜午後は避ける（可能であれば）
- 長い空きスロットは分割して候補にできる（例: 3時間の空き → 10:00〜11:00 を1候補として提案）

**禁止事項:**
- free-slots が返した有効な空き枠を「その日は忙しそう」等の主観的理由で除外してはならない
- 候補の取捨選択はユーザーが行う。Claude は検出された空き枠をすべて候補として提示する
- 3〜5候補に収まらない場合でも、有効な枠を切り捨てるより多めに提示する方がよい

**提案フォーマット（オンライン）:**

```
以下の日時が空いています：

【オンライン】
・3月4日（水）10:00〜11:00
・3月5日（木）14:00〜15:00
・3月10日（月）13:00〜14:00
・3月11日（火）10:00〜11:00
・3月12日（水）15:00〜16:00
```

**提案フォーマット（オンサイト）:**

オンサイトの場合、スロットの先頭+30分〜末尾-30分が会議本体。前後30分は移動枠。

```
以下の日時が空いています：

【オンサイト（ご訪問）】
・3月4日（水）10:00〜11:00（移動含む 09:30〜11:30）
・3月5日（木）14:00〜15:00（移動含む 13:30〜15:30）
・3月10日（月）13:00〜14:00（移動含む 12:30〜14:30）
```

- 曜日は必ず付ける（`3月4日（水）`）
- かっこは全角 `（` `）` を使う
- 相手に送るメール文面には移動枠は含めない（会議時間のみ記載）

**空きが見つからない場合:**
- 期間を広げる（+1週間）ことを提案する
- 所要時間を短くすることを提案する
- 営業時間外（早朝・夕方以降）を検討するか確認する
- 終日ブロッカーの確認: 特定の日に free-slots が0件でも、長時間ブロック（3h以上の単一予定で、件名に「Case」「ブロック」「※打ち合わせを入れないで」等を含む）がある場合、その日の実際の予定（appointments モード）を確認する。ブロック内に実際の会議がない時間帯があれば、ユーザーに「この時間帯は実際は空いていますが、候補に含めますか？」と確認する

### Step 4: 会議招集ドラフトを作成する

ユーザーが候補から日時を選んだら、Outlook に会議招集ドラフトを作成する。

**ユーザーの意図を判断する:**
- 「打ち合わせセットして」「会議を入れて」→ 日時確定後に会議招集まで進む
- 「空き時間を教えて」「候補日時を出して」→ Step 3 で終了（会議作成は求められていない）
- 判断がつかない場合 → Step 3 の提案後に「会議招集を作成しますか？」と確認する

**会議招集に必要な情報:**

Step 2 の `shared_calendars` から参加者のメールアドレスを取得済みなので、追加入力は不要。

| 項目 | 決定ロジック |
|------|-------------|
| 件名 | 下記の命名規則に従う |
| 開始・終了 | ユーザーが選んだ候補日時 |
| 出席者 | `shared_calendars[].resolved_email` + ユーザーが指定した社外参加者 |
| オンライン | 常に `--online-meeting` を付ける（デフォルト） |

**件名の命名規則:**

```
[★][プレフィックス] [用件]
```

- **★（リスケ可能マーク）**: リスケ可能な会議は先頭に `★` を付ける。リスケ不可なら付けない
  - デフォルト: インターナル → `★` あり、クライアント定例 → `★` なし
  - ユーザーが明示した場合はそれに従う
- **プレフィックス**: かっこは全角 `）` を使う
  - インターナル（pra社内のみ）: `pra）`
  - クライアントMTG: `[クライアント名]-pra）`
- **用件**: ユーザーが指定した内容（参加者名は件名に含めない）

**命名例:**

| 種別 | 件名例 | 説明 |
|------|--------|------|
| インターナル・リスケ可 | `★pra）提案関連相談` | 社内1on1 |
| インターナル・CTM | `★pra）XX案件CTM` | Case Team Meeting |
| インターナル・mini-CTM | `★pra）XX案件mini-CTM` | マネージャー+メンバー会議 |
| クライアント・定例 | `東京ガス-pra）XXX部長定例` | リスケ不可 |
| クライアント・SC | `ENEOS-pra）SC` | ステアリングコミッティ |
| クライアント・WG | `キョウデン-pra）WG` | ワーキング |

**会議種別の略語:**
- CTM: Case Team Meeting（パートナー含む社内MTG、日次・週次）
- mini-CTM: マネージャー＋メンバーの会議（朝夕に設定）
- SC: ステアリングコミッティ（役員クラス定例、月次等）
- WG: ワーキング（部長・課長クラス定例、週次等）

**コマンド:**

```bash
python ~/.claude/skills/outlook-mail-manager/scripts/outlook_mail.py \
  --mode draft-meeting \
  --subject "★pra）件名" \
  --start "YYYY-MM-DD HH:MM" \
  --end "YYYY-MM-DD HH:MM" \
  --attendees email1@example.com email2@example.com \
  --online-meeting
```

**パラメータ:**
- `--subject`: 上記命名規則に従った会議名
- `--start` / `--end`: `YYYY-MM-DD HH:MM` 形式
- `--attendees`: 必須出席者のメールアドレス（スペース区切り）
- `--optional-attendees`: 任意出席者のメールアドレス（スペース区切り）
- `--location`: 会場（オンサイトの場合）
- `--body`: 本文（オプション）
- `--online-meeting`: Outlook UI で会議を開く（Teams を手動で ON にして送信してもらう）

**Teams 会議について:**
New Outlook は COM API の `IsOnlineMeeting` を無視するため、`--online-meeting` は `.Display()` で UI 表示のみ行う。場所欄に「⚠ Teams会議をオンにしてください（ドラフト）」が自動挿入され、Teams トグルを ON にすると Teams 会議情報で上書きされて消える。

**完了後のメッセージ:**

```
会議招集ドラフトを作成しました。Outlook で Teams をオンにして送信してください。
```

## Examples

### Example 1: 自分の空き時間を検索

ユーザー: 「来週の空き時間を教えて」

1. 期間: 来週月曜〜金曜、所要時間: 60分（デフォルト）、参加者: 自分のみ
2. `--mode free-slots --start 2026-03-02 --end 2026-03-06 --min-duration 60`
3. 結果を日別に表示

### Example 2: メンバーとの共通空き時間（オンライン）

ユーザー: 「堀内さんと田中さんと30分のミーティングを調整したい」

1. AskUserQuestion → 参加者: 堀内,田中 / 期間: 直近2週間 / 所要時間: 30分 / 形式: オンライン
2. `--mode free-slots --start ... --end ... --min-duration 30 --shared-emails 堀内 田中`
3. 全員の共通空き時間から候補を提案

### Example 3: オンサイト（訪問）の日程調整

ユーザー: 「クライアント訪問の日程を調整したい」

1. AskUserQuestion → 参加者: 堀内 / 期間: 直近2週間 / 所要時間: 60分 / 形式: オンサイト
2. `--min-duration 120`（60分 + 移動前後30分×2）
3. 120分の空きスロットを検索し、先頭+30分〜末尾-30分を会議枠として提案

### Example 4: 打ち合わせセットして（空き検索→会議招集まで一気通貫）

ユーザー: 「溝江さんと1時間、今週水曜にインターナルの打ち合わせセットして」

1. 要件がすべて揃っている → AskUserQuestion スキップ
   - 参加者: 溝江 / 期間: 今週水曜 / 所要時間: 60分 / 形式: オンライン（社内なのでデフォルト）
2. `--mode free-slots --start 2026-03-04 --end 2026-03-04 --min-duration 60 --shared-emails 溝江`
3. 候補を提案、ユーザーが「13:00〜14:00」を選択
4. `shared_calendars` から `resolved_email` を取得し、命名規則に従って会議招集を作成:
   - インターナル → `pra）`、リスケ可能 → `★`
   ```
   --mode draft-meeting --subject "★pra）提案関連相談" \
   --start "2026-03-04 13:00" --end "2026-03-04 14:00" \
   --attendees mizoe.dai@pragmateches.com --online-meeting
   ```
5. 「会議招集ドラフトを作成しました。Outlook で Teams をオンにして送信してください。」

### Example 5: メール返信での日程提案

outlook-mail-manager の Step 4a から呼ばれた場合：

1. メール文脈から所要時間・参加者・オンサイト/オンラインを推定
2. 不足情報を AskUserQuestion で確認
3. 空き時間を検索
4. 候補をメール返信ドラフトに組み込み可能な形式で返す

## Error Handling

| エラー | 原因 | 対処 |
|--------|------|------|
| PYWIN32_NOT_INSTALLED | pywin32 未インストール | `pip install pywin32` |
| COM_CONNECTION_FAILED | Outlook 未起動/未設定 | Outlook を起動してリトライ |
| shared_calendars の status: "error" | 相手のカレンダーにアクセスできない | 権限不足か名前解決失敗。メールアドレスを正確に指定してリトライ |
| MEETING_DRAFT_FAILED | 会議ドラフト作成失敗 | パラメータ（日時形式等）を確認してリトライ |
| INVALID_DATETIME | 日時形式が不正 | `YYYY-MM-DD HH:MM` 形式で指定 |

## Notes

- このスキルは outlook-calendar スクリプトの `free-slots` モードを使う。スクリプト自体はデータ読み取りのみで、カレンダーを変更しない
- 社外の人のカレンダーは COM 経由では取得できない（同一 Exchange テナント内のみ）
- `--shared-emails` に表示名を使う場合、同姓の人がいると最初にマッチした人に解決される。確実を期すならメールアドレスを使う
