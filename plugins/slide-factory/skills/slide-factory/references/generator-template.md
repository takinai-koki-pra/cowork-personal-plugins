# Generator Script Template

`slide-{type}` スキルの生成スクリプト標準構造。
`slide-schedule` の `generate_schedule.py` から抽出したパターンに基づく。

## Standard Structure

```python
#!/usr/bin/env python3
"""
Generate a {type} PPTX from YAML configuration.

{1行で何を生成するか}

Usage:
    python generate_{type}.py config.yaml [-o output.pptx] [-t template.pptx]

Requirements:
    pip install python-pptx pyyaml lxml
"""

# ═══════════════════════════════════════════════════════════════
# Section 1: Imports
# ═══════════════════════════════════════════════════════════════

import argparse
import sys
import yaml
from pathlib import Path

from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.dml.color import RGBColor
from lxml import etree

# 追加: スライド種別固有のインポート
# from datetime import date, timedelta   # タイムライン系
# from collections import OrderedDict    # グループ化


# ═══════════════════════════════════════════════════════════════
# Section 2: Layout Constants (EMU)
#
# analyze_reference.py の出力から抽出。
# コメントで「なぜこの値か」を必ず記載する。
# ═══════════════════════════════════════════════════════════════

SLIDE_WIDTH = 12192000   # 13.33 in (widescreen)
SLIDE_HEIGHT = 6858000   # 7.50 in

# ── 水平ゾーン ──
CONTENT_LEFT = 481012           # コンテンツ領域の左端
# ...（analyze_reference.py の position_inches を参照）

# ── タイトル ──
TITLE_LEFT = 479875
TITLE_TOP = 243218
TITLE_WIDTH = 11232247
TITLE_HEIGHT = 738000

# ── コンテンツ領域 ──
# GRID_TOP = ...               # コンテンツ描画開始位置
# ROW_HEIGHT = ...              # 行の高さ

# ── フォント ──
FONT_FAMILY = "Meiryo UI"
TEXT_COLOR = RGBColor(0x00, 0x00, 0x00)

# ── XML 名前空間 ──
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


# ═══════════════════════════════════════════════════════════════
# Section 3: Domain Utilities
#
# スライド種別固有のヘルパー関数。
# 例: 日付計算、ツリー走査、グリッド座標計算
# ═══════════════════════════════════════════════════════════════

# def calculate_layout(...):
#     """レイアウト計算のメインロジック"""
#     pass


# ═══════════════════════════════════════════════════════════════
# Section 4: YAML Config Parser
# ═══════════════════════════════════════════════════════════════

def parse_config(yaml_path: str) -> dict:
    with open(yaml_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # バリデーション・正規化
    # ...

    return config


# ═══════════════════════════════════════════════════════════════
# Section 5: Shape Helpers
#
# shape-primitives.md から必要なパターンを選んでコピー。
# スライド種別に合わせてデフォルト値を調整。
# ═══════════════════════════════════════════════════════════════

# ここに add_textbox, add_cell, add_bar, add_line 等を配置
# （shape-primitives.md 参照）


# ═══════════════════════════════════════════════════════════════
# Section 6: Main Generation Logic
#
# YAML config → slide shapes の変換ロジック。
# ここがスライド種別ごとに最も異なる部分。
# ═══════════════════════════════════════════════════════════════

def generate(config: dict, template_path: Path, output_path: Path) -> None:
    prs = Presentation(str(template_path))
    slide = prs.slides[0]

    # 既存コンテンツをクリア
    for shape in list(slide.shapes):
        shape._element.getparent().remove(shape._element)

    # ── タイトル ──
    # add_textbox(slide, TITLE_LEFT, TITLE_TOP, config.get("title", ""),
    #             font_size=Pt(28), theme_color=MSO_THEME_COLOR.ACCENT_1,
    #             width=TITLE_WIDTH, height=TITLE_HEIGHT)

    # ── レイアウト計算 ──
    # layout = calculate_layout(config)

    # ── コンテンツ描画 ──
    # for item in config["items"]:
    #     ...

    # ── グリッド線・装飾 ──
    # ...

    # ── 保存 ──
    prs.save(str(output_path))
    print(f"Generated: {output_path}")


# ═══════════════════════════════════════════════════════════════
# Section 7: CLI Entry Point
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="Generate a {type} PPTX from YAML config."
    )
    parser.add_argument("config", help="Path to YAML config file")
    parser.add_argument(
        "-o", "--output", default="{type}.pptx",
        help="Output PPTX path"
    )
    parser.add_argument(
        "-t", "--template", default=None,
        help="Template PPTX path (default: assets/template.pptx)"
    )
    args = parser.parse_args()

    config = parse_config(args.config)

    if args.template:
        template_path = Path(args.template)
    else:
        template_path = Path(__file__).parent.parent / "assets" / "template.pptx"

    if not template_path.exists():
        print(f"Error: Template not found: {template_path}", file=sys.stderr)
        sys.exit(1)

    generate(config, template_path, Path(args.output))


if __name__ == "__main__":
    main()
```

## Checklist

新しいジェネレータスクリプトを書くときの確認項目:

- [ ] Layout Constants に analyze_reference.py の値を転記し、コメントで由来を記載
- [ ] `FONT_FAMILY` をテーマのフォントに合わせる（analyze_reference.py の `_fonts` から取得）
- [ ] ブランドカラーは `MSO_THEME_COLOR` を使用（RGB ハードコードしない）
- [ ] shape-primitives.md から必要なヘルパーをコピー
- [ ] コンテンツが多い場合の auto-scaling を実装
- [ ] YAML パーサーにバリデーション / デフォルト値を追加
- [ ] CLI で `--template` のデフォルトが `assets/template.pptx` を指す
- [ ] `PYTHONUTF8=1` でテスト実行
