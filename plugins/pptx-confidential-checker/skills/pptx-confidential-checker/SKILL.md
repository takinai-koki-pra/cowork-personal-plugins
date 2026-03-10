---
name: pptx-confidential-checker
description: >-
  PPTXファイルの各スライドを画像化し、Claude Visionで機密情報（クライアント名、
  固有プロダクト名、特定企業を識別できる情報）を自動検出する。
  提案書の流用前チェックやテンプレート化前のサニタイズ確認に使う。
  Use when user says "機密チェック", "confidential check", "提案書チェック",
  "クライアント名チェック", "情報漏洩チェック", "PPTX check", "スライドチェック",
  "sanitize check", "pptxチェック", "スライド確認",
  or wants to find client-specific information in a PowerPoint file.
argument-hint: "[pptx_file_path] [context?]"
metadata:
  author: pragmateches
  version: 1.0.0
  category: workflow-automation
  tags: [pptx, confidential, vision, checker]
---

# PPTX Confidential Checker

PPTXの各スライドを画像に変換し、Claude Vision で機密情報を自動検出するスキル。

## 処理フロー

```
PPTX → PDF (COM) → スライドPNG (pypdfium2) → Vision分析 → レポート
```

## Step 0: 入力バリデーション

1. 引数 `$ARGUMENTS` からファイルパスを取得する
   - 第1引数: PPTXファイルパス（必須）
   - 第2引数以降: コンテキスト情報（任意。例: "A社向けに作った提案書をB社に流用したい"）
2. ファイルが `.pptx` または `.ppt` であることを確認
3. ファイルが存在することを確認
4. 作業ディレクトリを作成: `/tmp/pptx-check-{YYYYMMDD-HHmmss}/`
   - 日本語パスでCOM変換が失敗するため、必ず `/tmp` 配下を使う

## Step 1: PPTX → スライド画像に変換

`conversion-reference.md` を参照して Python スクリプトを生成し実行する。

### 依存パッケージの確認

```bash
python -c "import comtypes; import pypdfium2" 2>/dev/null || uv pip install comtypes pypdfium2
```

`uv` が無い場合は `pip install comtypes pypdfium2` にフォールバック。

### 変換スクリプトの生成と実行

1. `conversion-reference.md` の Python テンプレートを参照し、スクリプトを `/tmp/pptx-check-{ts}/convert.py` に生成
2. 引数: `<pptx_path> <output_dir>`
3. 実行: `python /tmp/pptx-check-{ts}/convert.py "<pptx_path>" "/tmp/pptx-check-{ts}"`
4. 出力確認:
   - `/tmp/pptx-check-{ts}/converted.pdf` — 変換済みPDF
   - `/tmp/pptx-check-{ts}/slides/slide_0001.png` ... — スライド画像
   - `/tmp/pptx-check-{ts}/manifest.json` — スライド一覧

## Step 2: Vision 分析

`manifest.json` を Read ツールで読み込み、各スライド画像を順番に分析する。

### 分析手順

1. manifest.json を読み取り、スライド総数を確認
2. **50枚以下**: 全スライドを順番に分析
3. **50枚超**: 2パスアプローチ
   - Pass 1: 3枚おきにスキャン（slide 1, 4, 7, 10, ...）で問題箇所の傾向を把握
   - Pass 2: Pass 1 で問題が見つかったスライドの前後も含め、残りの未チェックスライドを分析
4. 各スライド画像を **Read ツール** で読み込む（Claude Vision が自動的に画像を解析）
5. 以下の分析基準で各スライドを評価する

### 分析基準

各スライド画像に対して、以下の観点で機密・固有情報を検出する:

#### 検出対象カテゴリ

| # | カテゴリ | 例 |
|---|---------|---|
| 1 | **企業名・クライアント名** | 特定の会社名、ブランド名、組織名（自社 "PRA" を除く） |
| 2 | **固有プロダクト名** | 特定企業のために作られた/名付けられた製品・サービス名 |
| 3 | **プロジェクト固有情報** | プロジェクトコード、案件名、契約番号 |
| 4 | **人名** | クライアント担当者名、連絡先情報 |
| 5 | **ロゴ・ブランド要素** | 企業ロゴ、特定企業のブランドカラーで明確にデザインされた要素 |
| 6 | **数値・KPI** | 特定クライアントの売上、ユーザー数等の非公開指標 |
| 7 | **日付・スケジュール** | 特定案件に紐づく固有の日程（汎用的な "Week 1-4" 等はOK） |
| 8 | **URL・ドメイン** | クライアント固有のURL、システムドメイン |

#### 判定基準

- **基本原則**: 「別のクライアントへの提案に流用する場合に問題になるか」が判断基準
- 自社（発表者側）の情報は基本OK。相手先の固有情報がNG
- 業界一般用語・技術用語はOK（例: "DX推進", "AWS", "React"）
- 固有名詞がNG（例: "○○株式会社", "Project Phoenix"）
- コンテキスト情報が提供されている場合、それを加味して判断する
  - 例: "A社向け" と言われたら、A社関連の情報を重点的にチェック
- 迷う場合は「要確認」（medium）として報告する

#### 検出結果のフォーマット

各検出項目を以下の構造で記録する:

```
- category: 検出カテゴリ番号（1-8）
- content: 検出された具体的な文字列・要素
- location: スライド上の位置（タイトル、本文、フッター、ロゴ位置 等）
- severity: high（明確な固有情報）/ medium（要確認）/ low（念のため報告）
- suggestion: 対処案（汎用名に置換、削除、マスク 等）
```

## Step 3: レポート生成

全スライドの分析が完了したら、以下のフォーマットで Markdown レポートを生成する。

### レポートフォーマット

```markdown
# 機密情報チェックレポート

## 概要

| 項目 | 値 |
|------|---|
| ファイル | {pptx_filename} |
| スライド数 | {total_slides} |
| チェック日時 | {datetime} |
| コンテキスト | {context or "なし"} |

## 判定結果

| 深刻度 | 件数 |
|--------|------|
| :red_circle: HIGH | {n} |
| :orange_circle: MEDIUM | {n} |
| :white_circle: LOW | {n} |

**総合判定: {PASS / WARN / FAIL}**

- **PASS**: 機密情報は検出されませんでした
- **WARN**: 要確認の項目があります（medium/low のみ）
- **FAIL**: 明確な機密情報が含まれています（high あり）

---

## 問題スライド詳細

### Slide {N} — {severity_badge}

| # | カテゴリ | 検出内容 | 位置 | 深刻度 | 対処案 |
|---|---------|---------|------|--------|--------|
| 1 | 企業名 | "株式会社ABC" | タイトル | HIGH | 「対象企業」に置換 |
| 2 | ロゴ | ABC社ロゴマーク | 右上ヘッダー | HIGH | 自社ロゴに差替え |

### Slide {M} — {severity_badge}
...

---

## クリーンスライド

以下のスライドでは機密情報は検出されませんでした:
Slide 1, 3, 5, 7, ...

---

## 推奨アクション

1. Slide {N}: タイトルの「株式会社ABC」を「対象企業」に変更
2. Slide {N}: ヘッダーロゴを自社ロゴまたは汎用デザインに差替え
3. ...
```

### レポートの出力先

- **デフォルト**: 会話内に直接表示
- ユーザーがファイル保存を希望した場合: PPTXと同じディレクトリに `{pptx_name}_機密チェック_{date}.md` として保存

## Step 4: クリーンアップ

- 一時ファイルの場所をユーザーに通知: `/tmp/pptx-check-{ts}/`
- 「スライド画像を確認したい場合はこのディレクトリを参照してください」と案内
- 再起動時に自動削除される

## 注意事項

- PowerPoint がインストールされている Windows PC でのみ動作する
- COM 変換中は PowerPoint が一時的に起動する（自動で閉じる）
- 日本語ファイル名の PPTX も処理可能（/tmp に ASCII パスでコピーして変換）
- パスワード保護された PPTX は変換できない（エラーを報告する）
