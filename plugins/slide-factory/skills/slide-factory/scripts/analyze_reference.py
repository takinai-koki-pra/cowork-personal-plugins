#!/usr/bin/env python3
"""
Analyze a reference PPTX and extract structural data for all shapes.

Outputs a JSON report containing shape types, positions (EMU), sizes,
text content, font properties, colors, fills, and theme information.
This report is used by the slide-factory workflow to understand a slide's
structure before generating a reusable skill.

Usage:
    python analyze_reference.py <reference.pptx> [-o output.json]

Requirements:
    pip install python-pptx lxml
"""

import argparse
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.dml.color import RGBColor
from lxml import etree

# XML namespaces used in OOXML
NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}


def emu_to_inches(emu: int) -> float:
    """Convert EMU to inches for human-readable output."""
    return round(emu / 914400, 2)


def extract_color(color_format) -> dict | None:
    """Extract color info from a ColorFormat object."""
    try:
        if color_format is None:
            return None
        # Check theme color first
        try:
            tc = color_format.theme_color
            if tc is not None:
                return {"type": "theme", "value": str(tc), "name": tc.name if hasattr(tc, 'name') else str(tc)}
        except (AttributeError, TypeError):
            pass
        # Check RGB
        try:
            rgb = color_format.rgb
            if rgb is not None:
                return {"type": "rgb", "value": str(rgb)}
        except (AttributeError, TypeError):
            pass
    except Exception:
        pass
    return None


def extract_fill(shape) -> dict:
    """Extract fill information from a shape."""
    try:
        fill = shape.fill
        if fill is None:
            return {"type": "none"}

        fill_type = fill.type
        if fill_type is None:
            return {"type": "none"}

        result = {"type": str(fill_type)}

        if str(fill_type) == "SOLID (1)" or "SOLID" in str(fill_type):
            result["type"] = "solid"
            try:
                fc = fill.fore_color
                result["color"] = extract_color(fc)
            except Exception:
                pass
        elif "BACKGROUND" in str(fill_type):
            result["type"] = "background"
        elif "GRADIENT" in str(fill_type):
            result["type"] = "gradient"
        elif "PATTERN" in str(fill_type):
            result["type"] = "pattern"
        elif "PICTURE" in str(fill_type):
            result["type"] = "picture"

        return result
    except Exception:
        return {"type": "unknown"}


def extract_line(shape) -> dict | None:
    """Extract line/border properties from a shape."""
    try:
        line = shape.line
        if line is None:
            return None

        result = {}
        try:
            if line.width is not None:
                result["width_emu"] = int(line.width)
                result["width_pt"] = round(int(line.width) / 12700, 2)
        except Exception:
            pass

        try:
            result["color"] = extract_color(line.color)
        except Exception:
            pass

        try:
            if line.dash_style is not None:
                result["dash_style"] = str(line.dash_style)
        except Exception:
            pass

        return result if result else None
    except Exception:
        return None


def extract_text_runs(paragraph) -> list[dict]:
    """Extract text runs with formatting from a paragraph."""
    runs = []
    for run in paragraph.runs:
        run_data = {"text": run.text}
        font = run.font
        if font.name:
            run_data["font_name"] = font.name
        if font.size:
            run_data["font_size_pt"] = round(int(font.size) / 12700, 1)
        if font.bold is not None:
            run_data["bold"] = font.bold
        if font.italic is not None:
            run_data["italic"] = font.italic
        if font.underline is not None:
            run_data["underline"] = font.underline

        color = extract_color(font.color)
        if color:
            run_data["color"] = color

        runs.append(run_data)
    return runs


def extract_paragraphs(text_frame) -> list[dict]:
    """Extract all paragraphs with formatting from a text frame."""
    paragraphs = []
    for para in text_frame.paragraphs:
        para_data = {
            "text": para.text,
            "runs": extract_text_runs(para),
        }
        if para.alignment is not None:
            para_data["alignment"] = str(para.alignment)

        # Check for bullet
        pPr = para._element.find(f'{{{NS["a"]}}}pPr')
        if pPr is not None:
            marL = pPr.get("marL")
            indent = pPr.get("indent")
            if marL or indent:
                para_data["margin_left"] = marL
                para_data["indent"] = indent
            buChar = pPr.find(f'{{{NS["a"]}}}buChar')
            if buChar is not None:
                para_data["bullet"] = buChar.get("char", "•")

        paragraphs.append(para_data)
    return paragraphs


def extract_table(shape) -> dict:
    """Extract table data from a table shape."""
    table = shape.table
    rows_data = []
    for row_idx, row in enumerate(table.rows):
        cells = []
        for col_idx, cell in enumerate(row.cells):
            cell_data = {
                "row": row_idx,
                "col": col_idx,
                "text": cell.text,
            }
            if cell.text:
                cell_data["paragraphs"] = extract_paragraphs(cell.text_frame)
            cells.append(cell_data)
        rows_data.append(cells)

    return {
        "rows": len(table.rows),
        "columns": len(table.columns),
        "row_heights": [int(r.height) for r in table.rows],
        "column_widths": [int(c.width) for c in table.columns],
        "data": rows_data,
    }


def analyze_shape(shape) -> dict:
    """Extract all relevant properties from a single shape."""
    result = {
        "shape_id": shape.shape_id,
        "name": shape.name,
        "shape_type": str(shape.shape_type) if shape.shape_type else "unknown",
        "left": int(shape.left) if shape.left is not None else None,
        "top": int(shape.top) if shape.top is not None else None,
        "width": int(shape.width) if shape.width is not None else None,
        "height": int(shape.height) if shape.height is not None else None,
    }

    # Human-readable position
    if result["left"] is not None:
        result["position_inches"] = {
            "left": emu_to_inches(result["left"]),
            "top": emu_to_inches(result["top"]),
            "width": emu_to_inches(result["width"]),
            "height": emu_to_inches(result["height"]),
        }

    # Rotation
    if shape.rotation:
        result["rotation"] = shape.rotation

    # Fill and line
    try:
        result["fill"] = extract_fill(shape)
    except Exception:
        pass

    try:
        line_data = extract_line(shape)
        if line_data:
            result["line"] = line_data
    except Exception:
        pass

    # Text content
    if shape.has_text_frame:
        tf = shape.text_frame
        result["has_text"] = True
        result["text"] = tf.text
        result["paragraphs"] = extract_paragraphs(tf)
        result["word_wrap"] = tf.word_wrap

        # Text frame margins
        margins = {}
        for attr in ["margin_left", "margin_right", "margin_top", "margin_bottom"]:
            val = getattr(tf, attr, None)
            if val is not None:
                margins[attr] = int(val)
        if margins:
            result["text_margins"] = margins

    # Table
    if shape.has_table:
        result["table"] = extract_table(shape)

    # Chart
    if shape.has_chart:
        chart = shape.chart
        result["chart"] = {
            "chart_type": str(chart.chart_type) if chart.chart_type else "unknown",
        }

    # Group shapes
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        result["group_shapes"] = [analyze_shape(child) for child in shape.shapes]

    # Connector-specific info (start/end points from XML)
    elem = shape._element
    if elem.tag.endswith("}cxnSp") or "cxnSp" in elem.tag:
        result["is_connector"] = True
        xfrm = elem.find(f'.//{{{NS["a"]}}}xfrm')
        if xfrm is not None:
            flipH = xfrm.get("flipH")
            flipV = xfrm.get("flipV")
            if flipH:
                result["flip_horizontal"] = flipH
            if flipV:
                result["flip_vertical"] = flipV

    # Picture
    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
        result["is_picture"] = True

    # Auto shape type
    try:
        if hasattr(shape, "auto_shape_type") and shape.auto_shape_type is not None:
            result["auto_shape_type"] = str(shape.auto_shape_type)
    except Exception:
        pass

    return result


def extract_theme_colors(presentation) -> dict:
    """Extract theme color definitions from the presentation's theme XML."""
    colors = {}
    try:
        theme_part = presentation.slide_masters[0].element
        theme_elem = None

        # Navigate to theme via relationships
        for rel in presentation.slide_masters[0].part.rels.values():
            if "theme" in rel.reltype:
                theme_xml = rel.target_part.blob
                theme_elem = etree.fromstring(theme_xml)
                break

        if theme_elem is not None:
            # Extract color scheme
            clrScheme = theme_elem.find(f'.//{{{NS["a"]}}}clrScheme')
            if clrScheme is not None:
                color_names = [
                    "dk1", "lt1", "dk2", "lt2",
                    "accent1", "accent2", "accent3", "accent4",
                    "accent5", "accent6", "hlink", "folHlink",
                ]
                for name in color_names:
                    elem = clrScheme.find(f'{{{NS["a"]}}}{name}')
                    if elem is not None:
                        # Could be srgbClr or sysClr
                        srgb = elem.find(f'{{{NS["a"]}}}srgbClr')
                        if srgb is not None:
                            colors[name] = f"#{srgb.get('val', '000000')}"
                        else:
                            sys_clr = elem.find(f'{{{NS["a"]}}}sysClr')
                            if sys_clr is not None:
                                colors[name] = f"system:{sys_clr.get('lastClr', sys_clr.get('val', ''))}"

            # Extract font scheme
            fontScheme = theme_elem.find(f'.//{{{NS["a"]}}}fontScheme')
            if fontScheme is not None:
                major = fontScheme.find(f'{{{NS["a"]}}}majorFont')
                minor = fontScheme.find(f'{{{NS["a"]}}}minorFont')
                fonts = {}
                if major is not None:
                    ea = major.find(f'{{{NS["a"]}}}ea')
                    latin = major.find(f'{{{NS["a"]}}}latin')
                    fonts["major"] = {
                        "latin": latin.get("typeface", "") if latin is not None else "",
                        "east_asian": ea.get("typeface", "") if ea is not None else "",
                    }
                if minor is not None:
                    ea = minor.find(f'{{{NS["a"]}}}ea')
                    latin = minor.find(f'{{{NS["a"]}}}latin')
                    fonts["minor"] = {
                        "latin": latin.get("typeface", "") if latin is not None else "",
                        "east_asian": ea.get("typeface", "") if ea is not None else "",
                    }
                colors["_fonts"] = fonts
    except Exception as e:
        colors["_error"] = str(e)

    return colors


def analyze_slide(slide, slide_number: int) -> dict:
    """Analyze all shapes on a single slide."""
    shapes = []
    for shape in slide.shapes:
        shapes.append(analyze_shape(shape))

    result = {
        "slide_number": slide_number,
        "shapes": shapes,
        "shape_count": len(shapes),
    }

    # Slide layout name
    try:
        result["layout_name"] = slide.slide_layout.name
    except Exception:
        pass

    return result


def analyze_presentation(pptx_path: str) -> dict:
    """Analyze the full presentation and return structured data."""
    prs = Presentation(pptx_path)

    result = {
        "file": pptx_path,
        "slide_dimensions": {
            "width": int(prs.slide_width),
            "height": int(prs.slide_height),
            "width_inches": emu_to_inches(int(prs.slide_width)),
            "height_inches": emu_to_inches(int(prs.slide_height)),
        },
        "slide_count": len(prs.slides),
        "theme": extract_theme_colors(prs),
        "slides": [],
    }

    for i, slide in enumerate(prs.slides):
        result["slides"].append(analyze_slide(slide, i + 1))

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Analyze a reference PPTX and output structural data as JSON."
    )
    parser.add_argument("pptx", help="Path to the reference PPTX file")
    parser.add_argument(
        "-o", "--output", default=None,
        help="Output JSON path (default: print to stdout)"
    )
    args = parser.parse_args()

    pptx_path = Path(args.pptx)
    if not pptx_path.exists():
        print(f"Error: File not found: {pptx_path}", file=sys.stderr)
        sys.exit(1)

    result = analyze_presentation(str(pptx_path))

    output_json = json.dumps(result, ensure_ascii=False, indent=2)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output_json, encoding="utf-8")
        print(f"Analysis saved: {args.output}")
        print(f"  Slides: {result['slide_count']}")
        for s in result["slides"]:
            print(f"  Slide {s['slide_number']}: {s['shape_count']} shapes")
    else:
        print(output_json)


if __name__ == "__main__":
    main()
