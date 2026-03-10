---
name: screen-recorder
description: >-
  デスクトップ画面を FFmpeg で録画し、Claude Vision でフレームを分析して
  キャプション（ASS字幕）を自動生成・焼き込みする。
  Claude Code のデモやツール紹介動画の作成に最適。
  録画の見せどころ設計（トリム位置提案）も自動で行う。
  Use when user says "画面録画", "screen record", "デモ録画",
  "キャプション付き録画", "録画開始", "作業画面を録画"。
metadata:
  author: pragmateches
  version: 1.0.0
  category: workflow-automation
  tags: [recording, screen-capture, ffmpeg, caption, demo]
---

# screen-recorder

## Purpose

デスクトップ画面を録画し、AI が映像を分析してクライアント向けキャプションを自動生成するスキル。
record-demo（Playwright 駆動）とは異なり、**ユーザーの手動操作**を録画する。
Claude Code 自体のデモ、ローカルフォルダ操作、複数アプリの連携など、ブラウザに限らない画面を撮れる。

## Prerequisites

- **FFmpeg**: `ffmpeg -version` で確認。未インストールなら `winget install Gyan.FFmpeg`
- **Node.js**: v18+

## Important

- 録画中は FFmpeg がバックグラウンドで実行される。Bash の `run_in_background` を使う
- `stop` 後、FFmpeg がファイルを書き終えるまで数秒待つこと
- フレーム分析では Read ツールで PNG を読み込む。大量に読むとコンテキストを消費するので Pass 1 で粗くスキャンしてから詳細分析に入る
- キャプションは `references/caption-style.md` のトーンで書く（業務価値を伝える、技術用語を避ける）

## Instructions

### Step 0: 録画準備

ユーザーの指示から以下を確認:
1. **録画目的**: 何のデモか（例: 「名刺管理スキルの紹介」）
2. **出力先**: 完成動画の保存先。デフォルトは `Attachments/{name}/`（Vault 内、git 管理外）
3. **ファイル名**: 出力ファイルのプレフィックス（未指定なら目的から推測）

### Step 1: 録画開始

**重要**: Raw 録画ファイルは `/tmp/{name}` に出力する。ユーザーのホームパスに日本語が含まれると FFmpeg がエラーになるため、一時ディレクトリを使う。完成動画だけを Attachments にコピーする。

```bash
node {skill_dir}/scripts/screen_record.mjs record --output /tmp/{name} --name {name}
```

**MUST**: Bash ツールの `run_in_background: true` で実行する。

録画が開始されたことをユーザーに伝え、デモ操作を促す:
> 録画を開始しました。デモ操作を行ってください。
> 終わったら「録画停止」と言ってください。

### Step 2: 録画停止

ユーザーが「録画停止」「stop」等と言ったら:

```bash
node {skill_dir}/scripts/screen_record.mjs stop
```

停止後、info コマンドで結果を確認:

```bash
node {skill_dir}/scripts/screen_record.mjs info
```

state.json の `outputFile` と `duration` を控える。
FFmpeg がファイナライズするまで 2-3 秒待ってから次のステップへ。

### Step 3: フレーム抽出

```bash
node {skill_dir}/scripts/screen_record.mjs extract --input {raw_video} --output /tmp/{name}/frames --interval 3
```

出力される `manifest.json` を Read で読み、総フレーム数と動画の長さを確認する。

### Step 4: フレーム分析 + キャプション生成

`references/analysis-guide.md` に従って分析を実行する。

**4a. Pass 1 — 全体把握（粗いスキャン）**

manifest.json のフレーム一覧から、3枚に1枚程度（約9秒間隔）を Read で読む。
録画全体の流れと画面構成を把握する。

**4b. Pass 2 — トリム位置の特定**

先頭の「録画開始」操作と末尾の「録画停止」操作が映っているフレームを特定。
それらを除いた本編の開始・終了秒を決める。

**4c. Pass 3 — 見せどころの詳細分析**

トリム範囲内のフレームを Read で読み、画面遷移・重要場面を特定する。

**4d. Pass 4 — キャプション生成**

見せどころに対して、録画目的を踏まえたキャプションを生成。
`references/caption-style.md` のトーンに従う。

結果をユーザーに提示:

```
## 分析結果

### トリム
- 本編: {start}秒 〜 {end}秒（前後の操作画面をカット）

### キャプション
| 時間 | テキスト |
|------|---------|
| 5.0s - 8.0s | 名刺管理スキルを起動 |
| 14.0s - 17.0s | 名刺画像をAIが自動認識 |
| ... | ... |

調整があれば教えてください。OKならこのまま動画を生成します。
```

### Step 5: ユーザー確認

ユーザーの承認を待つ。修正指示があれば反映する。

- トリム位置の変更
- キャプションのテキスト修正
- キャプションの追加・削除
- タイミングの調整

### Step 6: 動画生成

承認後、captions.json を作成し、ASS 字幕を生成、動画を合成する。

```bash
# 1. captions.json を書き出し（Write ツールで作成）
# フォーマット: [{ "start": 5.0, "end": 8.0, "text": "..." }, ...]

# 2. ASS 字幕生成
node {skill_dir}/scripts/screen_record.mjs generate-ass \
  --captions /tmp/{name}/captions.json \
  --output /tmp/{name}/captions.ass

# 3. トリム + 字幕焼き込み + WebM 出力
node {skill_dir}/scripts/screen_record.mjs compose \
  --input {raw_video} \
  --ass /tmp/{name}/captions.ass \
  --start {trim_start} \
  --end {trim_end} \
  --output Attachments/{name}/{name}.webm
```

**中間カットが必要な場合**（個人情報が映り込んだ区間の除去など）:

compose コマンドは単一トリムのみ対応。中間をカットするには FFmpeg を直接使う:

```bash
# 一時ディレクトリにファイルをコピーして作業（日本語パス回避）
WORKDIR=$(mktemp -d /tmp/sr-compose-XXXXXX)
cp {raw_video} "$WORKDIR/input.mkv"
cp /tmp/{name}/captions.ass "$WORKDIR/captions.ass"

# 2パート結合 + 字幕焼き込み
cd "$WORKDIR" && ffmpeg -y -i input.mkv \
  -filter_complex "[0:v]split=2[vin1][vin2]; \
    [vin1]trim=start={s1}:end={e1},setpts=PTS-STARTPTS[v1]; \
    [vin2]trim=start={s2}:end={e2},setpts=PTS-STARTPTS[v2]; \
    [v1][v2]concat=n=2:v=1:a=0[v]; \
    [v]ass=captions.ass[vout]" \
  -map "[vout]" -c:v libvpx-vp9 -b:v 2M -deadline good output.webm

# 完成動画をコピー
cp "$WORKDIR/output.webm" "Attachments/{name}/{name}.webm"
```

### Step 7: 結果報告

完成した動画のパスとサイズを報告:

```
録画完了:
- 動画: Attachments/{name}/{name}.webm（{size} MB, {duration}秒）
- キャプション: {n}個
- Raw: /tmp/{name}/{raw_file}（一時ファイル、再起動で消える）
```

## Examples

### Example 1: 名刺管理スキルのデモ録画

User: 「名刺管理スキルのデモを録画したい」

1. 録画目的: 名刺管理スキル（meishi-manager）の紹介
2. `record --output /tmp/meishi-demo --name meishi-demo` で録画開始
3. ユーザーがスキルを実行、結果を見せる
4. 「録画停止」→ フレーム抽出 → 分析
5. キャプション例:
   - "名刺管理スキルを起動"
   - "OneDrive から名刺画像を自動取得"
   - "Claude Vision で会社名・役職を抽出"
   - "既存マスターと重複チェック・マージ"
   - "処理完了 - 構造化JSONに自動登録"
6. ユーザー確認 → 動画生成

### Example 2: 短いワークフローのデモ

User: 「録画開始」（目的の説明なし）

1. 「何のデモを録画しますか？」と確認
2. ユーザー: 「ToDoの更新」
3. 録画開始 → ユーザー操作 → 録画停止
4. フレーム分析で自動的に操作内容を理解
5. キャプション生成 → 確認 → 動画出力

## Troubleshooting

### FFmpeg が見つからない
`winget install Gyan.FFmpeg` でインストール。インストール後、新しいターミナルで `ffmpeg -version` を確認。

### 録画ファイルが 0 バイト
FFmpeg が正常終了していない。`info` コマンドで exitCode を確認。gdigrab はデスクトップ合成が無効だと失敗する場合がある。

### フレーム抽出で画像が生成されない
入力ファイルのパスにスペースや日本語が含まれている場合、パスをダブルクォートで囲む。

### compose が遅い
VP9 エンコードは libx264 より遅い。2分の動画で 1-3分かかることがある。`--deadline good` を使用しているが、それでも遅い場合は正常。
