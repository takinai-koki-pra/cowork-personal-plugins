---
name: slide-refiner
description: Reads a slide image with Claude Vision, extracts each text element, and proposes context-aware revisions while preserving the original style, tone, and approximate character count. Compares current slide content against conversation context (project notes, meeting minutes, requirements docs) to identify what needs updating. Also fills in placeholder text (XXX, TBD, 未記入 etc.) by inferring content from context and matching the tone/style of surrounding text on the same slide. Use when user pastes a slide image and says "スライド修正", "スライドをリファイン", "この図を修正", "スライドの文言を直して", "コンテキストに合わせて修正", "XXXを埋めて", "穴埋め", "slide refine", "rewrite slide text", "update this slide", "fill in placeholders", or when the user shares a slide screenshot and asks to adapt it for a different project or context.
---

# Slide Refiner

スライド画像を読み取り、会話コンテキストに基づいてテキスト要素ごとの修正案を提示する。
プレースホルダー（XXX、TBD、未記入等）の穴埋めにも対応する。

## ワークフロー

### Step 1: スライド画像の読み取り

画像から以下を抽出する:

1. **タイトル**: スライドのメインタイトル
2. **テキストブロック**: 各テキスト領域（箇条書き、説明文、表セル、ラベル等）
3. **図中のテキスト**: アーキテクチャ図・フロー図内のラベルやボックス内テキスト
4. **注釈・補足**: 下部の補足説明やキャプション

各要素について以下を記録する:
- テキスト内容（原文そのまま）
- おおよその文字数
- 文体（体言止め / である調 / 名詞句 / 箇条書き等）
- 役割（見出し / 説明 / ラベル / 注釈）

### Step 2: コンテキストの特定

会話履歴から修正の根拠となる情報を収集する:
- ユーザーが明示した修正意図（「〇〇プロジェクト向けに書き換えて」等）
- 会話中のプロジェクトノート・議事録・要件定義
- 固有名詞の対応関係（例: ClipCraw → PKSHA個別UI）

コンテキストが不足している場合は、修正に必要な情報を質問する。

### Step 3: 要素ごとの修正案を作成

各テキスト要素に対して修正案を作成する。

制約:
- **文字数を大きく変えない**: 元テキストの±20%以内を目安にする。スライドのレイアウトが崩れないようにする
- **文体を揃える**: 元が体言止めなら体言止めで、箇条書きなら箇条書きで
- **トーンを維持**: フォーマルさ・カジュアルさのレベルを変えない
- **変更不要な要素はスキップ**: コンテキスト的に正しいテキストはそのまま

#### プレースホルダーの穴埋め

XXX・TBD・未記入等のプレースホルダーを検出した場合:
1. 同じスライド内の**記入済み要素**から文体パターンを抽出する（文末表現、句読点の有無、1項目あたりの文字数等）
2. コンテキスト（議事録・要件定義等）から該当要素に適切な内容を推論する
3. 抽出した文体パターンに合わせて生成する（例: 他が「〜として利用」なら同じ語尾で揃える）

### Step 4: 差分を提示

以下の形式で出力する:

```
## スライド修正案: 「{スライドタイトル}」

### 1. タイトル
- 現状: 〇〇〇〇
- 修正案: △△△△
- 理由: ～～

### 2. {要素の説明}（例: 左下の箇条書き1つ目）
- 現状: 〇〇〇〇
- 修正案: △△△△
- 理由: ～～

### 3. ...

---
変更なし: {変更不要だった要素のリスト}
```

理由は1行で簡潔に。コンテキストのどの情報に基づくかを明記する。

## 判断基準

### 修正すべきケース
- 別プロジェクトの固有名詞・製品名が残っている
- 事実関係がコンテキストと異なる（技術スタック、課題、構成等）
- 数値・日付が古い or 別案件のもの
- **プレースホルダー（XXX、TBD、未記入、空欄等）**: コンテキストから内容を推論して埋める。同じスライド内の記入済み要素から文体・文字数・トーンを分析し、それに揃えて生成する

### 修正しないケース
- 汎用的な表現で、コンテキストに関係なく正しいもの
- レイアウト上の装飾テキスト（ページ番号、コピーライト等）
- 修正の根拠がコンテキストにない場合（推測で書き換えない）

## 複数スライドの場合

ユーザーが複数枚のスライド画像を貼った場合、1枚ずつ順番に処理する。スライド間で用語・トーンの一貫性を保つ。
