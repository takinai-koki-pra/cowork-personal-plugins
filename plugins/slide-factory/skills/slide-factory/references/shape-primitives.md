# Shape Primitives

python-pptx で使える実証済みのシェイプ生成パターン集。
`generate_schedule.py` (slide-schedule) から抽出・汎用化したもの。

## Table of Contents

1. [Textbox](#textbox)
2. [Cell (Bordered Rectangle)](#cell)
3. [Bar (Filled Rectangle)](#bar)
4. [Line (Connector via XML)](#line)
5. [Rounded Rectangle](#rounded-rectangle)
6. [Circle / Oval](#circle)
7. [Arrow Connector](#arrow-connector)
8. [Native Table](#native-table)
9. [Theme Color Reference](#theme-color-reference)
10. [Vertical Center Text](#vertical-center-text)
11. [Auto-Scale Rows](#auto-scale-rows)

## Imports

すべてのパターンで共通:

```python
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.dml.color import RGBColor
from lxml import etree

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
```

## EMU Unit Reference

| Unit | EMU |
|------|-----|
| 1 inch | 914,400 |
| 1 cm | 360,000 |
| 1 pt | 12,700 |
| 1 mm | 36,000 |

Widescreen slide: 12,192,000 × 6,858,000 EMU (13.33" × 7.50")

---

## Textbox

スタイル付きテキストボックス。テーマカラー、箇条書き、アラインメント対応。

```python
def add_textbox(slide, left, top, text,
                font_size=Pt(12), bold=False, italic=False,
                width=None, height=182563,
                align=PP_ALIGN.LEFT, font_color=RGBColor(0,0,0),
                theme_color=None, bullet=False, font_name="Meiryo UI"):
    if width is None:
        width = 4000000  # デフォルト幅（適宜調整）

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = False

    p = tf.paragraphs[0]
    p.alignment = align

    # 箇条書き（ハンギングインデント + "•"）
    if bullet:
        pPr = p._element.get_or_add_pPr()
        pPr.set("marL", "228600")      # 0.25 in
        pPr.set("indent", "-171450")   # hanging
        buChar_xml = f'<a:buChar xmlns:a="{A_NS}" char="&#8226;"/>'
        pPr.append(etree.fromstring(buChar_xml))

    p.text = text

    if p.runs:
        run = p.runs[0]
        run.font.name = font_name
        run.font.size = font_size
        run.font.bold = bold
        run.font.italic = italic
        if theme_color is not None:
            run.font.color.theme_color = theme_color
        elif font_color is not None:
            run.font.color.rgb = font_color

    return txBox
```

**ポイント**:
- `theme_color` に `MSO_THEME_COLOR.ACCENT_1` 等を渡すとブランドカラーに自動対応
- `font_color` (RGB) は theme_color が None の場合のフォールバック
- `word_wrap = False` は1行テキスト向け。複数行なら `True` に変更

---

## Cell

ボーダー付き矩形 + 中央揃えテキスト。ヘッダーセルやデータセルに使用。

```python
def add_cell(slide, left, top, width, height, text,
             font_size=Pt(12), bold=False, font_name="Meiryo UI"):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.background()  # 透明
    shape.line.color.rgb = RGBColor(0, 0, 0)
    shape.line.width = Pt(0.75)

    tf = shape.text_frame
    tf.word_wrap = False
    tf.margin_left = Emu(18000)
    tf.margin_right = Emu(18000)
    tf.margin_top = 0
    tf.margin_bottom = 0

    # テキスト垂直中央揃え（XMLで設定）
    bodyPr = tf._txBody.find(f'{{{A_NS}}}bodyPr')
    if bodyPr is not None:
        bodyPr.set('anchor', 'ctr')

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = text

    if p.runs:
        run = p.runs[0]
        run.font.name = font_name
        run.font.size = font_size
        run.font.bold = bold
        run.font.color.rgb = RGBColor(0, 0, 0)

    return shape
```

**ポイント**:
- `shape.fill.background()` で透明背景
- `bodyPr.set('anchor', 'ctr')` でテキスト垂直中央

---

## Bar

塗りつぶし矩形（ボーダーなし）。ガントバー、プログレスバー等に使用。

```python
def add_bar(slide, left, top, width, height=98425,
            theme_color=MSO_THEME_COLOR.ACCENT_2):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.theme_color = theme_color
    shape.line.fill.background()  # ボーダーなし
    return shape
```

**ポイント**:
- テーマカラー使用でブランド自動対応
- `shape.line.fill.background()` でボーダー消去

---

## Line

直線（コネクタ）。XML直接挿入で位置精度を確保。グリッド線・セパレータ用。

```python
def add_line(slide, x1, y1, x2, y2, width=3175, color="7F7F7F"):
    P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    off_x, off_y = min(x1, x2), min(y1, y2)
    cx, cy = abs(x2 - x1), abs(y2 - y1)

    xml = (
        f'<p:cxnSp xmlns:p="{P_NS}" xmlns:a="{A_NS}" xmlns:r="{R_NS}">'
        f'  <p:nvCxnSpPr>'
        f'    <p:cNvPr id="0" name="Line"/>'
        f'    <p:cNvCxnSpPr/>'
        f'    <p:nvPr/>'
        f'  </p:nvCxnSpPr>'
        f'  <p:spPr>'
        f'    <a:xfrm>'
        f'      <a:off x="{off_x}" y="{off_y}"/>'
        f'      <a:ext cx="{cx}" cy="{cy}"/>'
        f'    </a:xfrm>'
        f'    <a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        f'    <a:ln w="{width}">'
        f'      <a:solidFill>'
        f'        <a:srgbClr val="{color}"/>'
        f'      </a:solidFill>'
        f'    </a:ln>'
        f'  </p:spPr>'
        f'</p:cxnSp>'
    )
    slide.shapes._spTree.append(etree.fromstring(xml))
```

**ポイント**:
- python-pptx のコネクタAPIより位置精度が高い
- `width`: EMU 単位（3175 ≈ 0.25pt, 6350 ≈ 0.5pt）
- `color`: 6桁HEX（"#" なし）

---

## Rounded Rectangle

角丸矩形。組織図のボックス、カード型要素に使用。

```python
def add_rounded_rect(slide, left, top, width, height, text,
                     fill_theme=MSO_THEME_COLOR.ACCENT_1,
                     font_size=Pt(12), font_color=RGBColor(0xFF,0xFF,0xFF),
                     font_name="Meiryo UI"):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.theme_color = fill_theme
    shape.line.fill.background()

    tf = shape.text_frame
    tf.word_wrap = True

    # 垂直中央
    bodyPr = tf._txBody.find(f'{{{A_NS}}}bodyPr')
    if bodyPr is not None:
        bodyPr.set('anchor', 'ctr')

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = text

    if p.runs:
        run = p.runs[0]
        run.font.name = font_name
        run.font.size = font_size
        run.font.color.rgb = font_color

    return shape
```

---

## Circle

円・楕円。KPIインジケータ、ステータスアイコン等に使用。

```python
def add_circle(slide, center_x, center_y, radius, text="",
               fill_theme=MSO_THEME_COLOR.ACCENT_1,
               font_size=Pt(14), font_color=RGBColor(0xFF,0xFF,0xFF)):
    left = center_x - radius
    top = center_y - radius
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, left, top, radius * 2, radius * 2
    )
    shape.fill.solid()
    shape.fill.fore_color.theme_color = fill_theme
    shape.line.fill.background()

    if text:
        tf = shape.text_frame
        bodyPr = tf._txBody.find(f'{{{A_NS}}}bodyPr')
        if bodyPr is not None:
            bodyPr.set('anchor', 'ctr')
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = text
        if p.runs:
            run = p.runs[0]
            run.font.size = font_size
            run.font.color.rgb = font_color

    return shape
```

---

## Arrow Connector

矢印付きコネクタ。フロー図、プロセス図用。

```python
def add_arrow(slide, x1, y1, x2, y2, width=12700, color="333333"):
    """矢印コネクタ（終点に矢印）。"""
    P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    off_x, off_y = min(x1, x2), min(y1, y2)
    cx, cy = abs(x2 - x1), abs(y2 - y1)

    # flipH/flipV for reverse direction
    flipH = ' flipH="1"' if x2 < x1 else ''
    flipV = ' flipV="1"' if y2 < y1 else ''

    xml = (
        f'<p:cxnSp xmlns:p="{P_NS}" xmlns:a="{A_NS}" xmlns:r="{R_NS}">'
        f'  <p:nvCxnSpPr>'
        f'    <p:cNvPr id="0" name="Arrow"/>'
        f'    <p:cNvCxnSpPr/>'
        f'    <p:nvPr/>'
        f'  </p:nvCxnSpPr>'
        f'  <p:spPr>'
        f'    <a:xfrm{flipH}{flipV}>'
        f'      <a:off x="{off_x}" y="{off_y}"/>'
        f'      <a:ext cx="{cx}" cy="{cy}"/>'
        f'    </a:xfrm>'
        f'    <a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>'
        f'    <a:ln w="{width}">'
        f'      <a:solidFill>'
        f'        <a:srgbClr val="{color}"/>'
        f'      </a:solidFill>'
        f'      <a:tailEnd type="triangle"/>'
        f'    </a:ln>'
        f'  </p:spPr>'
        f'</p:cxnSp>'
    )
    slide.shapes._spTree.append(etree.fromstring(xml))
```

---

## Native Table

python-pptx ネイティブのテーブル。比較表、データグリッド用。

```python
def add_table(slide, left, top, width, height, rows, cols,
              headers=None, data=None, font_name="Meiryo UI"):
    table_shape = slide.shapes.add_table(rows, cols, left, top, width, height)
    table = table_shape.table

    # ヘッダー行
    if headers:
        for i, header in enumerate(headers):
            cell = table.cell(0, i)
            cell.text = header
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for run in p.runs:
                    run.font.name = font_name
                    run.font.size = Pt(11)
                    run.font.bold = True

    # データ行
    if data:
        for row_idx, row_data in enumerate(data):
            for col_idx, value in enumerate(row_data):
                cell = table.cell(row_idx + (1 if headers else 0), col_idx)
                cell.text = str(value)
                for p in cell.text_frame.paragraphs:
                    for run in p.runs:
                        run.font.name = font_name
                        run.font.size = Pt(10)

    return table_shape
```

---

## Theme Color Reference

`MSO_THEME_COLOR` の主要値:

| 定数 | 用途（pragmateches テーマ） |
|------|---------------------------|
| `ACCENT_1` | プライマリカラー（タイトル等） |
| `ACCENT_2` | セカンダリカラー（バー、ハイライト） |
| `ACCENT_3` | 補助カラー |
| `DARK_1` | メインテキスト（通常は黒） |
| `DARK_2` | サブテキスト（グレー） |
| `LIGHT_1` | 背景色（通常は白） |

ブランドカラーには **常にテーマカラーを使う**。RGB直指定はテーマ非依存の色（グリッド線のグレー等）にのみ使用。

---

## Vertical Center Text

テキストを矩形内で垂直中央に配置する XML 操作:

```python
bodyPr = tf._txBody.find(f'{{{A_NS}}}bodyPr')
if bodyPr is not None:
    bodyPr.set('anchor', 'ctr')   # 垂直中央
    bodyPr.set('anchorCtr', '0')  # テキスト範囲は中央でなく左揃え維持
```

---

## Auto-Scale Rows

コンテンツがスライドに収まらない場合の自動縮小パターン:

```python
total_rows = sum(1 + len(s["activities"]) for s in sections)
needed_height = SECTION_GAP + total_rows * ROW_HEIGHT + ...
max_content_height = SLIDE_HEIGHT - GRID_TOP - 200000  # 下マージン

if needed_height > max_content_height:
    scale = max_content_height / needed_height
    row_h = int(ROW_HEIGHT * scale)
    sec_gap = int(SECTION_GAP * scale)
    bar_h = int(BAR_HEIGHT * scale)
else:
    row_h = ROW_HEIGHT
    sec_gap = SECTION_GAP
    bar_h = BAR_HEIGHT
```

行数に比例してすべての垂直間隔を一律縮小する。フォントサイズは最小 10pt 以下にしない。
