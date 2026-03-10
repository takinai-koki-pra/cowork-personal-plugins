# サイズ算出アルゴリズム（Presentation モード）

Presentation モード専用。ノード・フォントサイズをページサイズとフロー構造から動的に算出する。

## ページサイズ

| アスペクト比 | pageWidth | pageHeight | 用途 |
|------------|-----------|------------|------|
| 4:3（デフォルト） | 1200 | 900 | スライド標準 |
| 16:9 | 1600 | 900 | ワイドスクリーン |
| 3:2 | 1200 | 800 | 中間比率 |
| ユーザー指定 | 指定値 | 指定値 | カスタム |

ユーザーがアスペクト比を指定しない場合は **4:3（1200x900）** を使用する。

## 算出手順

### Step 1: レイアウトパラメータ

```
label_width = 100           （レーンラベル幅）
margin_right = 20           （右余白）
margin_top = 10             （上余白）
title_height = 0            （タイトルなし）
chevron_height = 40         （矢羽根高さ、使わない場合 0）
chevron_gap = 15            （矢羽根とレーン間のスペース）
margin_bottom = 15          （下余白）
```

### Step 2: レーン高さ

```
利用可能高さ = pageHeight - margin_top - title_height - chevron_height - chevron_gap - margin_bottom
lane_height = floor(利用可能高さ / レーン数)
```

### Step 3: レーン背景幅

```
bg_width = pageWidth - label_width - margin_right
```

### Step 4: ノードサイズ

```
利用可能幅 = bg_width - (左マージン 30) - (右マージン 30)
node_gap_ratio = 0.3        （ノード幅に対するギャップの比率）
max_columns = フロー内の最大列数

node_width = floor(利用可能幅 / (max_columns + (max_columns - 1) * node_gap_ratio))
node_width = min(node_width, 200)   （上限 200px）
node_width = max(node_width, 100)   （下限 100px）

node_gap = floor(node_width * node_gap_ratio)

node_height = floor(lane_height * 0.40)
node_height = min(node_height, 80)   （上限 80px）
node_height = max(node_height, 40)   （下限 40px）
```

### Step 5: 派生ノードサイズ

| ノード種別 | width | height |
|-----------|-------|--------|
| プロセス（角丸四角） | node_width | node_height |
| 分岐（ひし形） | floor(node_width × 0.75) | floor(node_height × 1.1) |
| 開始/終了（楕円） | floor(node_width × 0.70) | floor(node_height × 0.70) |
| データベース（円柱） | floor(node_width × 0.75) | floor(node_height × 0.85) |
| ドキュメント | node_width | node_height |
| 注記 | node_width | floor(node_height × 0.85) |

### Step 6: フォントサイズ

```
node_font = floor(node_height * 0.30)
node_font = min(node_font, 22)    （上限 22pt）
node_font = max(node_font, 11)    （下限 11pt）
```

| 要素 | fontSize | fontStyle |
|------|----------|-----------|
| 図タイトル | なし（タイトル不要） | - |
| レーンラベル | **20pt 固定** | 1 (Bold) |
| 矢羽根 | node_font | 1 (Bold) |
| ノード内テキスト | node_font | 0 (Regular) |
| エッジラベル | node_font - 2 (下限 9pt) | 0 (Regular) |
| 注記・補足 | node_font - 4 (下限 8pt) | 0 (Regular) |

## レイアウト座標（動的算出）

```
x=0        x=label_w                         x=pageWidth-margin
|          |                                 |
|ラベル     |        レーン背景                 |
| label_w  |        bg_width                  |
```

- レーンラベル: x=0, width=label_width, height=lane_height
- レーン背景: x=label_width, width=bg_width
- ノード開始: x=label_width + 30（左マージン）
- ノード横間隔: node_gap（= node_width × 0.3）
- レーン高さ: lane_height（全レーン統一）
- レーン間隔: 0px（隙間なく配置）

## 計算例（4レーン + 矢羽根、4:3、列数5）

```
pageWidth=1200, pageHeight=900, レーン数=4, 列数=5

利用可能高さ = 900 - 10 - 0 - 40 - 15 - 15 = 820
lane_height = floor(820 / 4) = 205

bg_width = 1200 - 100 - 20 = 1080
利用可能幅 = 1080 - 30 - 30 = 1020
node_width = floor(1020 / (5 + 4 * 0.3)) = floor(1020 / 6.2) = 164
node_gap = floor(164 * 0.3) = 49

node_height = floor(205 * 0.40) = 82 → min(82, 80) = 80

node_font = floor(80 * 0.30) = 24 → min(24, 22) = 22

レーンラベル: 20pt (固定)
ノード: 22pt
エッジラベル: 20pt
矢羽根: 22pt
```

## 自己レビューループ

生成した drawio を画像化し、自分で確認して修正する。

```
loop (最大3回):
  1. .drawio ファイルを保存（Write ツール）
  2. draw.io CLI で PNG にエクスポート（Bash ツール）
     コマンド: draw.io.exe --export --format png --output <出力先>.png <入力>.drawio
  3. PNG を読み込み（Read ツール）で目視確認
  4. 以下の観点でチェック:
     - テキストがノードからはみ出していないか
     - ノード同士が重なっていないか
     - 矢印が正しく接続されているか
     - 余白が過剰でないか（もっと大きくできるか）
     - フォントが小さすぎないか
     - レーンラベルとレーン背景が密着しているか
     - 同一レーン内のノードの Y 座標が揃っているか
  5. 問題があれば .drawio の XML を修正して次のループへ
  6. 問題がなければループ終了
```

draw.io CLI が利用できない場合:
- `mcp__drawio__open_drawio_xml` で表示し、ユーザーにスクリーンショットを依頼する

## 最終出力（Presentation モード）

- `.drawio` ファイル（編集可能）
- `.png` ファイル（最終版の画像）
- 両方を同じディレクトリに保存する
