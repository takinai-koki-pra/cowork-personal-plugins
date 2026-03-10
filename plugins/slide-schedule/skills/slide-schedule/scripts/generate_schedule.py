#!/usr/bin/env python3
"""
Generate a schedule Gantt chart PPTX from YAML configuration.

Reads a YAML config defining the schedule (title, key message, time period,
sections with activities and date ranges) and renders it onto a branded
PowerPoint template slide.

Usage:
    python generate_schedule.py config.yaml [-o output.pptx] [-t template.pptx]

Requirements:
    pip install python-pptx pyyaml lxml
"""

import argparse
import sys
import yaml
from datetime import date, timedelta, datetime
from pathlib import Path
from collections import OrderedDict

from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.dml.color import RGBColor
from lxml import etree


# ═══════════════════════════════════════════════════════════════
# Layout Constants (EMU — 1 inch = 914400 EMU)
# Derived from the pragmateches branded template analysis.
# ═══════════════════════════════════════════════════════════════

SLIDE_WIDTH = 12192000   # 13.33 in (widescreen)
SLIDE_HEIGHT = 6858000   # 7.50 in

# ── Horizontal zones ──
CONTENT_LEFT = 481012          # Left border of the content grid
ACTIVITY_TEXT_LEFT = 552450    # Left edge of activity text labels
DATE_AREA_LEFT = 5167313       # Left edge of date column area
DATE_AREA_RIGHT = 11631613     # Right edge of date column area
DATE_AREA_WIDTH = DATE_AREA_RIGHT - DATE_AREA_LEFT  # 6,464,300

# ── Title & key message ──
TITLE_LEFT = 479875
TITLE_TOP = 243218
TITLE_WIDTH = 11232247
TITLE_HEIGHT = 738000

KEY_MSG_LEFT = 480328
KEY_MSG_TOP = 981218
KEY_MSG_WIDTH = 11231794
KEY_MSG_HEIGHT = 623745

# ── Date header area ──
MONTH_HEADER_TOP = 1989137
MONTH_HEADER_HEIGHT = 260350
WEEK_LABEL_TOP = 2249488       # Week label row
WEEK_LABEL_HEIGHT = 260350

# ── Content grid ──
GRID_TOP = 2509838             # Top of the activity/bar area

# ── Row spacing ──
ROW_HEIGHT = 269875            # Vertical distance between item rows
BAR_OFFSET = 34925             # Bar is rendered slightly below the text baseline
BAR_HEIGHT = 98425             # Thickness of each Gantt bar
SECTION_GAP = 65087            # Space above/below section separator lines
ACTIVITY_TEXT_HEIGHT = 182563  # Height of each activity text box

# ── Grid lines ──
GRID_LINE_WIDTH = 3175         # ~0.25 pt
GRID_LINE_COLOR = "7F7F7F"     # Medium gray

# ── Typography ──
FONT_FAMILY = "Meiryo UI"
TEXT_COLOR = RGBColor(0x00, 0x00, 0x00)

# ── XML namespace ──
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


# ═══════════════════════════════════════════════════════════════
# Date Utilities
# ═══════════════════════════════════════════════════════════════

def parse_date(d):
    """Parse a date value from YAML (string or date object)."""
    if isinstance(d, date):
        return d
    return datetime.strptime(str(d), "%Y-%m-%d").date()


def get_business_days(start: date, end: date) -> list[date]:
    """Return all weekdays (Mon–Fri) in [start, end]."""
    days = []
    d = start
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


def snap_to_business_day(d: date, direction: str = "forward") -> date:
    """Snap a weekend date to the nearest weekday."""
    if d.weekday() < 5:
        return d
    delta = timedelta(days=1) if direction == "forward" else timedelta(days=-1)
    while d.weekday() >= 5:
        d += delta
    return d


def get_month_groups(business_days: list[date]) -> OrderedDict:
    """Group business days by (year, month). Returns OrderedDict."""
    groups = OrderedDict()
    for d in business_days:
        groups.setdefault((d.year, d.month), []).append(d)
    return groups


def get_month_week_groups(business_days: list[date]) -> list[tuple]:
    """Group business days into weekly cells within each month.

    Returns list of (month_number, week_label, [days]).

    Week assignment rules:
    - Weeks are month-scoped: each week belongs entirely to one month.
    - A calendar week spanning months is split at the month boundary.
    - Within a month, a new week starts every Monday.
    - Partial weeks with <=2 business days at month edges are merged
      into the adjacent week (first partial → next, last partial → prev).
    """
    result = []
    for (year, month), days in get_month_groups(business_days).items():
        # Split into weeks (Monday starts a new week)
        weeks = []
        current = []
        for d in days:
            if current and d.weekday() == 0:
                weeks.append(current)
                current = []
            current.append(d)
        if current:
            weeks.append(current)

        # Merge partial weeks (<=2 days) into adjacent week
        if len(weeks) > 1 and len(weeks[0]) <= 2:
            weeks[1] = weeks[0] + weeks[1]
            weeks.pop(0)
        if len(weeks) > 1 and len(weeks[-1]) <= 2:
            weeks[-2] = weeks[-2] + weeks[-1]
            weeks.pop()

        for i, w in enumerate(weeks):
            result.append((month, f"{i + 1}W", w))
    return result


# ═══════════════════════════════════════════════════════════════
# YAML Config Parser
# ═══════════════════════════════════════════════════════════════

def parse_config(yaml_path: str) -> dict:
    with open(yaml_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    config["period"]["start"] = parse_date(config["period"]["start"])
    config["period"]["end"] = parse_date(config["period"]["end"])

    for section in config["sections"]:
        for activity in section["activities"]:
            if "bars" in activity:
                for bar in activity["bars"]:
                    bar["start"] = parse_date(bar["start"])
                    bar["end"] = parse_date(bar["end"])
            else:
                activity["bars"] = [
                    {
                        "start": parse_date(activity["start"]),
                        "end": parse_date(activity["end"]),
                    }
                ]

    # Parse holidays (optional)
    config.setdefault("holidays", [])
    for h in config["holidays"]:
        h["start"] = parse_date(h["start"])
        h["end"] = parse_date(h["end"])

    return config


# ═══════════════════════════════════════════════════════════════
# Shape Helpers
# ═══════════════════════════════════════════════════════════════

def add_line(slide, x1, y1, x2, y2, width=GRID_LINE_WIDTH, color=GRID_LINE_COLOR):
    """Add a straight line (connector) to the slide via raw XML."""
    P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    off_x, off_y = min(x1, x2), min(y1, y2)
    cx, cy = abs(x2 - x1), abs(y2 - y1)

    xml = (
        f'<p:cxnSp xmlns:p="{P_NS}" xmlns:a="{A_NS}" xmlns:r="{R_NS}">'
        f"  <p:nvCxnSpPr>"
        f'    <p:cNvPr id="0" name="Line"/>'
        f"    <p:cNvCxnSpPr/>"
        f"    <p:nvPr/>"
        f"  </p:nvCxnSpPr>"
        f"  <p:spPr>"
        f"    <a:xfrm>"
        f'      <a:off x="{off_x}" y="{off_y}"/>'
        f'      <a:ext cx="{cx}" cy="{cy}"/>'
        f"    </a:xfrm>"
        f'    <a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        f'    <a:ln w="{width}">'
        f"      <a:solidFill>"
        f'        <a:srgbClr val="{color}"/>'
        f"      </a:solidFill>"
        f"    </a:ln>"
        f"  </p:spPr>"
        f"</p:cxnSp>"
    )
    slide.shapes._spTree.append(etree.fromstring(xml))


def add_textbox(
    slide,
    left,
    top,
    text,
    font_size=Pt(12),
    bold=False,
    italic=False,
    width=None,
    height=ACTIVITY_TEXT_HEIGHT,
    align=PP_ALIGN.LEFT,
    font_color=TEXT_COLOR,
    theme_color=None,
    bullet=False,
):
    """Add a styled text box. Returns the created shape."""
    if width is None:
        width = DATE_AREA_LEFT - left - 50000

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = False

    p = tf.paragraphs[0]
    p.alignment = align

    # Bullet formatting (hanging indent with "•")
    if bullet:
        pPr = p._element.get_or_add_pPr()
        pPr.set("marL", "228600")      # 0.25 in left margin
        pPr.set("indent", "-171450")   # hanging indent
        buChar_xml = (
            f'<a:buChar xmlns:a="{A_NS}"'
            ' char="&#8226;"/>'
        )
        pPr.append(etree.fromstring(buChar_xml))

    p.text = text

    if p.runs:
        run = p.runs[0]
        run.font.name = FONT_FAMILY
        run.font.size = font_size
        run.font.bold = bold
        run.font.italic = italic
        if theme_color is not None:
            run.font.color.theme_color = theme_color
        elif font_color is not None:
            run.font.color.rgb = font_color

    return txBox


def add_cell(slide, left, top, width, height, text,
             font_size=Pt(12), bold=False):
    """Add a bordered cell (rectangle) with centered text."""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.background()  # transparent
    shape.line.color.rgb = RGBColor(0, 0, 0)
    shape.line.width = Pt(0.75)

    tf = shape.text_frame
    tf.word_wrap = False
    tf.margin_left = Emu(18000)
    tf.margin_right = Emu(18000)
    tf.margin_top = 0
    tf.margin_bottom = 0

    # Vertical center via XML
    bodyPr = tf._txBody.find(f'{{{A_NS}}}bodyPr')
    if bodyPr is not None:
        bodyPr.set('anchor', 'ctr')

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = text

    if p.runs:
        run = p.runs[0]
        run.font.name = FONT_FAMILY
        run.font.size = font_size
        run.font.bold = bold
        run.font.color.rgb = TEXT_COLOR

    return shape


def add_holiday_overlay(slide, left, top, width, height, name):
    """Add a semi-transparent holiday overlay with vertical text."""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(0xD0, 0xD0, 0xD0)
    shape.line.fill.background()

    # Set fill transparency (50% opacity)
    try:
        ns = {'a': A_NS}
        srgb = shape._element.find('.//a:solidFill/a:srgbClr', ns)
        if srgb is not None:
            etree.SubElement(srgb, f'{{{A_NS}}}alpha').set('val', '50000')
    except Exception:
        pass  # Fallback to opaque

    # Vertical centered text
    tf = shape.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    bodyPr = tf._txBody.find(f'{{{A_NS}}}bodyPr')
    if bodyPr is not None:
        bodyPr.set('vert', 'vert270')
        bodyPr.set('anchor', 'ctr')

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = name

    if p.runs:
        run = p.runs[0]
        run.font.name = FONT_FAMILY
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x80, 0x80, 0x80)

    return shape


# ═══════════════════════════════════════════════════════════════
# Main Generation Logic
# ═══════════════════════════════════════════════════════════════

def generate(config: dict, template_path: Path, output_path: Path) -> None:
    prs = Presentation(str(template_path))
    slide = prs.slides[0]

    # Clear all existing content shapes
    for shape in list(slide.shapes):
        shape._element.getparent().remove(shape._element)

    # ── Compute date layout ──
    period_start = config["period"]["start"]
    period_end = config["period"]["end"]
    bdays = get_business_days(period_start, period_end)

    if not bdays:
        print("Error: No business days in the specified period.", file=sys.stderr)
        sys.exit(1)

    # ── Equal-width week columns ──
    week_groups = get_month_week_groups(bdays)
    num_weeks = len(week_groups)
    week_width = DATE_AREA_WIDTH // num_weeks

    week_cells = []
    for i, (month, label, days) in enumerate(week_groups):
        left = DATE_AREA_LEFT + i * week_width
        week_cells.append({
            'month': month, 'label': label,
            'left': left, 'width': week_width,
            'days': days, 'index': i,
        })

    # Fix rounding: extend last cell to DATE_AREA_RIGHT
    if week_cells:
        week_cells[-1]['width'] = DATE_AREA_RIGHT - week_cells[-1]['left']

    # ── Date-to-position mapping ──
    # Each business day maps to a proportional sub-position within its week.
    date_pos = {}  # date -> (week_index, day_index, days_in_week)
    for wc in week_cells:
        days = wc['days']
        n = len(days)
        for j, d in enumerate(days):
            date_pos[d] = (wc['index'], j, n)

    def date_x_left(d):
        """X of the left edge of a date's slot within its week."""
        d = snap_to_business_day(d, "forward")
        if d in date_pos:
            wi, j, n = date_pos[d]
            wc = week_cells[wi]
            return int(wc['left'] + j * wc['width'] / n)
        for bd in reversed(bdays):
            if bd <= d and bd in date_pos:
                wi, j, n = date_pos[bd]
                wc = week_cells[wi]
                return int(wc['left'] + j * wc['width'] / n)
        return DATE_AREA_LEFT

    def date_x_right(d):
        """X of the right edge of a date's slot within its week."""
        d = snap_to_business_day(d, "backward")
        if d in date_pos:
            wi, j, n = date_pos[d]
            wc = week_cells[wi]
            return int(wc['left'] + (j + 1) * wc['width'] / n)
        for bd in reversed(bdays):
            if bd <= d and bd in date_pos:
                wi, j, n = date_pos[bd]
                wc = week_cells[wi]
                return int(wc['left'] + (j + 1) * wc['width'] / n)
        return DATE_AREA_RIGHT

    def bar_span(start, end):
        """Return (left_x, width) for a Gantt bar."""
        x1 = date_x_left(snap_to_business_day(start, "forward"))
        x2 = date_x_right(snap_to_business_day(end, "backward"))
        return x1, max(x2 - x1, week_width // 5)

    # ── Compute section/activity layout (positions only) ──
    sections = config["sections"]

    total_rows = sum(1 + len(s["activities"]) for s in sections)
    num_separators = len(sections) - 1
    max_content_height = SLIDE_HEIGHT - GRID_TOP - 200000
    needed_height = (
        SECTION_GAP
        + total_rows * ROW_HEIGHT
        + num_separators * SECTION_GAP * 2
        + ACTIVITY_TEXT_HEIGHT + SECTION_GAP
    )
    if needed_height > max_content_height:
        scale = max_content_height / needed_height
        row_h = int(ROW_HEIGHT * scale)
        sec_gap = int(SECTION_GAP * scale)
        bar_off = int(BAR_OFFSET * scale)
        bar_h = int(BAR_HEIGHT * scale)
    else:
        row_h = ROW_HEIGHT
        sec_gap = SECTION_GAP
        bar_off = BAR_OFFSET
        bar_h = BAR_HEIGHT

    act_font = Pt(12)  # Always 12pt minimum

    # Collect render items for z-order control
    text_items = []  # [{left, top, text, bold, bullet, font_size}, ...]
    bar_items = []   # [(x, y, w, h), ...]

    y = GRID_TOP + sec_gap
    h_lines = [GRID_TOP]

    for sec_idx, section in enumerate(sections):
        text_items.append({
            'left': ACTIVITY_TEXT_LEFT, 'top': y, 'text': section["name"],
            'bold': True, 'bullet': False, 'font_size': act_font,
        })
        y += row_h

        for act in section["activities"]:
            text_items.append({
                'left': ACTIVITY_TEXT_LEFT, 'top': y, 'text': act["name"],
                'bold': False, 'bullet': True, 'font_size': act_font,
            })
            for bar_def in act["bars"]:
                bx, bw = bar_span(bar_def["start"], bar_def["end"])
                bar_items.append((bx, y + bar_off, bw, bar_h))
            y += row_h

        if sec_idx < len(sections) - 1:
            sep_y = y - row_h + ACTIVITY_TEXT_HEIGHT + sec_gap
            h_lines.append(sep_y)
            y = sep_y + sec_gap
        else:
            sep_y = y - row_h + ACTIVITY_TEXT_HEIGHT + sec_gap
            h_lines.append(sep_y)

    bottom_y = h_lines[-1]

    # ══════════════════════════════════════════════════════════
    # Render in z-order (back → front)
    # ══════════════════════════════════════════════════════════

    # ── Layer 1: Title and key message ──
    add_textbox(
        slide, TITLE_LEFT, TITLE_TOP,
        config.get("title", "スケジュール"),
        font_size=Pt(24), bold=False, italic=False,
        width=TITLE_WIDTH, height=TITLE_HEIGHT,
        theme_color=MSO_THEME_COLOR.ACCENT_1,
    )

    km_box = add_textbox(
        slide, KEY_MSG_LEFT, KEY_MSG_TOP,
        config.get("key_message", ""),
        font_size=Pt(18),
        width=KEY_MSG_WIDTH, height=KEY_MSG_HEIGHT,
    )
    km_box.text_frame.word_wrap = True

    # ── Layer 2: Header cells ──
    # Month boxes
    month_groups = get_month_groups(bdays)
    for (_year, month), _days in month_groups.items():
        month_weeks = [wc for wc in week_cells if wc['month'] == month]
        if month_weeks:
            left = month_weeks[0]['left']
            right = month_weeks[-1]['left'] + month_weeks[-1]['width']
            add_cell(
                slide, left, MONTH_HEADER_TOP, right - left, MONTH_HEADER_HEIGHT,
                f"{month}月", font_size=Pt(14), bold=True,
            )

    # Week boxes (equal width)
    for wc in week_cells:
        add_cell(
            slide, wc['left'], WEEK_LABEL_TOP, wc['width'], WEEK_LABEL_HEIGHT,
            wc['label'], font_size=Pt(10),
        )

    # Activity header cell
    header_height = GRID_TOP - MONTH_HEADER_TOP
    add_cell(
        slide, CONTENT_LEFT, MONTH_HEADER_TOP,
        DATE_AREA_LEFT - CONTENT_LEFT, header_height,
        "Activity", font_size=Pt(12), bold=True,
    )

    # ── Layer 3: Grid lines (behind bars) ──
    # Horizontal separators
    for sy in h_lines:
        add_line(slide, CONTENT_LEFT, sy, DATE_AREA_RIGHT, sy)

    # Vertical lines at every week boundary (including left edge of 1W)
    for wc in week_cells:
        x = wc['left']
        idx = wc['index']
        is_month_boundary = (
            idx > 0 and week_cells[idx - 1]['month'] != wc['month']
        )
        if is_month_boundary:
            add_line(slide, x, GRID_TOP, x, bottom_y, width=6350, color="4F4F4F")
        else:
            add_line(slide, x, GRID_TOP, x, bottom_y)

    # Left and right borders
    add_line(slide, CONTENT_LEFT, GRID_TOP, CONTENT_LEFT, bottom_y)
    add_line(slide, DATE_AREA_RIGHT, GRID_TOP, DATE_AREA_RIGHT, bottom_y)

    # ── Layer 4: Holiday overlays ──
    for holiday in config.get("holidays", []):
        hx1 = date_x_left(snap_to_business_day(holiday["start"], "forward"))
        hx2 = date_x_right(snap_to_business_day(holiday["end"], "backward"))
        if hx2 > hx1:
            add_holiday_overlay(
                slide, hx1, GRID_TOP, hx2 - hx1,
                bottom_y - GRID_TOP, holiday["name"],
            )

    # ── Layer 5: Gantt bars (on top of grid lines) ──
    for bx, by, bw, bh_val in bar_items:
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, bx, by, bw, bh_val)
        shape.fill.solid()
        shape.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_2
        shape.line.fill.background()

    # ── Layer 6: Text labels (topmost) ──
    for item in text_items:
        add_textbox(
            slide, item['left'], item['top'], item['text'],
            bold=item['bold'], bullet=item['bullet'],
            font_size=item['font_size'],
        )

    # ── Save ──
    prs.save(str(output_path))
    print(f"Generated: {output_path}")


# ═══════════════════════════════════════════════════════════════
# CLI Entry Point
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="Generate a schedule Gantt chart PPTX from YAML config."
    )
    parser.add_argument("config", help="Path to YAML config file")
    parser.add_argument(
        "-o", "--output", default="schedule.pptx", help="Output PPTX path (default: schedule.pptx)"
    )
    parser.add_argument(
        "-t",
        "--template",
        default=None,
        help="Template PPTX path (default: assets/template.pptx relative to this script)",
    )
    args = parser.parse_args()

    config = parse_config(args.config)

    # Resolve template path
    if args.template:
        template_path = Path(args.template)
    else:
        template_path = Path(__file__).parent.parent / "assets" / "template.pptx"

    if not template_path.exists():
        print(f"Error: Template not found at {template_path}", file=sys.stderr)
        print(
            "Run create_template.py first, or specify --template.",
            file=sys.stderr,
        )
        sys.exit(1)

    generate(config, template_path, Path(args.output))


if __name__ == "__main__":
    main()
