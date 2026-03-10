# draw.io XML 詳細リファレンス

## 共通スタイル（白黒）

全ノード共通: `fillColor=#FFFFFF;strokeColor=#000000;fontColor=#000000;`
全エッジ共通: `edgeStyle=orthogonalEdgeStyle;strokeColor=#000000;strokeWidth=1;`

- Standard モード: `fontSize=13;` を固定で付ける。
- Presentation モード: `fontSize` は `references/sizing-algorithm.md` の算出値を使う。

## ノード形状

| 用途 | style |
|------|-------|
| 通常プロセス | `rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;fontSize=<モード依存>;` |
| 判定・分岐 | `rhombus;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;fontSize=<モード依存>;` |
| ドキュメント | `shape=document;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;fontSize=<モード依存>;` |
| データベース | `shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=8;fillColor=#FFFFFF;strokeColor=#000000;fontSize=<モード依存>;` |
| 注記・ノート | `shape=note;whiteSpace=wrap;html=1;size=14;fillColor=#FFFFFF;strokeColor=#000000;fontSize=<モード依存>;` |
| テキストラベル | `text;html=1;fontSize=20;fontStyle=1;align=center;verticalAlign=middle;whiteSpace=wrap;fontColor=#000000;` |
| 開始/終了 | `ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;fontSize=<モード依存>;` |

**Standard モード** では `<モード依存>` を `13`（注記のみ `10`）に置換する。
**Presentation モード** では算出値に置換する。

## エッジスタイル

全エッジに `edgeStyle=orthogonalEdgeStyle;` を必ず付ける（斜め矢印禁止）。

| 種類 | style |
|------|-------|
| メインフロー | `edgeStyle=orthogonalEdgeStyle;endArrow=block;endFill=1;strokeWidth=1;strokeColor=#000000;` |
| 戻りフロー | `edgeStyle=orthogonalEdgeStyle;endArrow=block;endFill=1;dashed=1;strokeWidth=1;strokeColor=#000000;` |
| 参照・依存 | `edgeStyle=orthogonalEdgeStyle;endArrow=open;endFill=0;dashed=1;strokeWidth=1;strokeColor=#000000;` |

ラベル付きエッジ: `value="ラベル"` + `fontStyle=0;fontSize=<モード依存>;` を追加。
飛び越え線（交差回避）: `jumpStyle=arc;jumpSize=6;` をエッジスタイルに追加。

往復エッジのオフセット（waypoints）:
```xml
<mxCell id="e_return" value="NG" style="edgeStyle=orthogonalEdgeStyle;endArrow=block;endFill=1;dashed=1;strokeWidth=1;strokeColor=#000000;fontStyle=0;fontSize=11;" edge="1" source="d2" target="n3" parent="1">
  <mxGeometry relative="1" as="geometry">
    <Array as="points">
      <mxPoint x="820" y="310" />
    </Array>
  </mxGeometry>
</mxCell>
```
- 往路と復路が重なる場合、復路に `<Array as="points">` で中間点を追加し ~10px ずらす。

## ノードサイズ（Standard モード固定値）

| ノード種別 | width | height |
|-----------|-------|--------|
| プロセス | 130 | 55 |
| 分岐 | 100 | 60 |
| 開始/終了 | 100 | 40 |
| ドキュメント | 130 | 55 |
| データベース | 100 | 50 |
| 注記 | 130 | 50 |

Presentation モードでは `references/sizing-algorithm.md` に従い動的に算出する。

## スイムレーン擬似実装パターン

swimlane コンテナは使わない。背景矩形 + ラベルで実現する。

レーン背景（透明 + 黒枠）:
```xml
<mxCell id="bg1" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#000000;" vertex="1" parent="1">
  <mxGeometry x="<label_width>" y="<Y>" width="<bg_width>" height="<lane_height>" as="geometry" />
</mxCell>
```

レーンラベル（矩形、レーン高さに一致、レーン背景と密着）:
```xml
<mxCell id="lb1" value="レーン名" style="rounded=0;whiteSpace=wrap;html=1;fontSize=<モード依存>;fontStyle=1;align=center;verticalAlign=middle;fillColor=#E8E8E8;strokeColor=#000000;fontColor=#000000;" vertex="1" parent="1">
  <mxGeometry x="0" y="<Y>" width="<label_width>" height="<lane_height>" as="geometry" />
</mxCell>
```

### Standard モードのレイアウト値

- レーンラベル: x=0, width=130, height=100（レーン背景と密着）
- レーン背景: x=130, width=ノード配置範囲+余白, height=100
- ノード開始: x=170
- ノード横間隔: 40px
- レーン高さ: 100px（全レーン統一。分岐等で足りなければ 120px に揃える）
- レーン間隔: 0px（隙間なく配置）

### Presentation モードのレイアウト値

全て動的算出。`references/sizing-algorithm.md` を参照。

## 禁止事項

| 禁止 | 理由 |
|------|------|
| `style="swimlane;..."` + 子ノード | エッジがレーンを跨げない |
| ノードを `parent="lane1"` にする | エッジが描画されない |
| 色の使用（fillColor に白黒以外） | 白黒ルール違反 |
| strokeWidth を 1 以外にする | 線の太さ統一ルール違反 |
| edgeStyle なし（斜め矢印） | 直角折れ線ルール違反 |
| レーンごとに異なる height | レーン高さ統一ルール違反 |
| XMLコメント内の `--` | XMLパースエラー |
| `\n` で改行 | 効かない。`&#xa;` を使う |
| `pageWidth`/`pageHeight` が小さい | ノードが見切れる |
| レーンラベルが `rounded=1` や `text` スタイル | 矩形ルール違反 |
| レーンラベルとレーン背景の間に隙間 | 密着配置ルール違反 |
| ノードがレーン背景からはみ出し | 収容ルール違反 |

## プロセス概要の矢羽根（オプション）

フェーズや時期の概観を示す矢羽根（chevron）をレーン上部に配置する。

```xml
<mxCell id="ph1" value="フェーズ1" style="shape=step;perimeter=stepPerimeter;whiteSpace=wrap;html=1;fixedSize=1;size=20;fillColor=#FFFFFF;strokeColor=#000000;fontSize=12;fontStyle=1;fontColor=#000000;" vertex="1" parent="1">
  <mxGeometry x="130" y="55" width="400" height="35" as="geometry" />
</mxCell>
<mxCell id="ph2" value="フェーズ2" style="shape=step;perimeter=stepPerimeter;whiteSpace=wrap;html=1;fixedSize=1;size=20;fillColor=#FFFFFF;strokeColor=#000000;fontSize=12;fontStyle=1;fontColor=#000000;" vertex="1" parent="1">
  <mxGeometry x="530" y="55" width="400" height="35" as="geometry" />
</mxCell>
```

- `size=20`: 矢先の深さ（px）
- 矢羽根は隣接配置（隙間なし）。前の矢羽根の x+width = 次の矢羽根の x。
- 矢羽根を使う場合、レーン開始 y を下げる（例: y=95）。
