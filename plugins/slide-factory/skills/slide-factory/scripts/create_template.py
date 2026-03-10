#!/usr/bin/env python3
"""
Create a blank template PPTX from an existing branded slide.

Strips all content shapes while preserving the slide master (branding,
theme colors, copyright). The result is a blank slide ready for a
generator script to populate.

Usage:
    python create_template.py <source.pptx> <output_template.pptx>

Requirements:
    pip install python-pptx
"""

import sys
from pathlib import Path
from pptx import Presentation


def create_template(source_path: str, output_path: str) -> None:
    prs = Presentation(source_path)

    if len(prs.slides) == 0:
        print("Error: Source PPTX has no slides.", file=sys.stderr)
        sys.exit(1)

    slide = prs.slides[0]

    # Remove ALL shapes from the slide content.
    # The slide master and layout (branding, copyright, theme) are preserved
    # automatically — they live in separate XML parts.
    elements = [shape._element for shape in slide.shapes]
    for elem in elements:
        elem.getparent().remove(elem)

    # Remove any extra slides beyond the first
    while len(prs.slides) > 1:
        rId = prs.slides._sldIdLst[-1].get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        )
        prs.part.drop_rel(rId)
        prs.slides._sldIdLst.remove(prs.slides._sldIdLst[-1])

    prs.save(output_path)
    print(f"Template saved: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <source.pptx> <output_template.pptx>")
        sys.exit(1)
    create_template(sys.argv[1], sys.argv[2])
