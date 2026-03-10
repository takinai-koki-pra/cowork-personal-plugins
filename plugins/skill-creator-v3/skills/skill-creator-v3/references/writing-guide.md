# Writing Guide: Anti-patterns and Content Guidelines

## Contents
- Conciseness
- Anti-patterns to avoid
- Content guidelines
- Script guidelines
- MCP and dependencies

## Conciseness

The context window is a public good. Every token in SKILL.md competes with conversation history and other context.

**Default assumption: Claude is already very smart.** Only add context Claude doesn't already have.

Bad (~150 tokens):
```markdown
## Extract PDF text

PDF (Portable Document Format) files are a common file format that contains
text, images, and other content. To extract text from a PDF, you'll need to
use a library. There are many libraries available for PDF processing, but we
recommend pdfplumber because it's easy to use...
```

Good (~50 tokens):
````markdown
## Extract PDF text

Use pdfplumber for text extraction:

```python
import pdfplumber
with pdfplumber.open("file.pdf") as pdf:
    text = pdf.pages[0].extract_text()
```
````

## Anti-patterns to Avoid

### Too many options

Bad: "Use pypdf, or pdfplumber, or PyMuPDF, or pdf2image, or..."

Good: "Use pdfplumber for text extraction. For scanned PDFs requiring OCR, use pdf2image with pytesseract instead."

Provide a default with an escape hatch for specific cases.

### Time-sensitive information

Bad:
```markdown
If you're doing this before August 2025, use the old API.
After August 2025, use the new API.
```

Good:
```markdown
## Current method
Use the v2 API endpoint: `api.example.com/v2/messages`

## Old patterns
<details>
<summary>Legacy v1 API (deprecated)</summary>
The v1 endpoint is no longer supported.
</details>
```

### Inconsistent terminology

Bad: Mix "API endpoint", "URL", "API route", "path" for the same concept.

Good: Pick "API endpoint" and use it everywhere.

### Windows-style paths

Bad: `scripts\helper.py`, `reference\guide.md`

Good: `scripts/helper.py`, `reference/guide.md`

### Deeply nested references

Bad:
```
SKILL.md -> advanced.md -> details.md -> actual information
```

Good:
```
SKILL.md -> advanced.md (contains the actual information)
SKILL.md -> details.md (contains the actual information)
```

### "When to Use" in the body

The body is only loaded AFTER triggering. Putting "When to Use This Skill" in the body is useless — that information must be in the frontmatter description.

### Over-explaining concepts Claude knows

Don't explain what PDFs are, what JSON is, how Python imports work, etc. Only add domain-specific knowledge Claude lacks.

### Vague file names

Bad: `docs/file1.md`, `docs/file2.md`

Good: `references/finance.md`, `references/sales.md`

## Content Guidelines

### Structure for discoverability

For reference files >100 lines, add a table of contents at the top:
```markdown
# API Reference

## Contents
- Authentication and setup
- Core methods (create, read, update, delete)
- Advanced features (batch operations, webhooks)
- Error handling patterns

## Authentication and setup
...
```

### Avoid duplication

Information should live in either SKILL.md or reference files, not both. Keep only essential workflow guidance in SKILL.md; move detailed schemas, examples, and reference material to reference files.

### Large reference files

For files >10k words, include grep patterns in SKILL.md:
```markdown
Find specific metrics:
grep -i "revenue" references/finance.md
grep -i "pipeline" references/sales.md
```

## Script Guidelines

### Solve, don't punt

Good:
```python
def process_file(path):
    try:
        with open(path) as f:
            return f.read()
    except FileNotFoundError:
        print(f"File {path} not found, creating default")
        with open(path, "w") as f:
            f.write("")
        return ""
```

Bad:
```python
def process_file(path):
    return open(path).read()  # Just fails
```

### Document constants

Good:
```python
# HTTP requests typically complete within 30 seconds
REQUEST_TIMEOUT = 30

# Most intermittent failures resolve by the second retry
MAX_RETRIES = 3
```

Bad:
```python
TIMEOUT = 47  # Why 47?
RETRIES = 5   # Why 5?
```

### Visual analysis

When inputs can be rendered as images, have Claude analyze them visually:
```markdown
1. Convert PDF to images: `python scripts/pdf_to_images.py form.pdf`
2. Analyze each page image to identify form fields
```

## MCP and Dependencies

### MCP tool references

Always use fully qualified names: `ServerName:tool_name`

```markdown
Use the BigQuery:bigquery_schema tool to retrieve table schemas.
Use the GitHub:create_issue tool to create issues.
```

### Package dependencies

Don't assume packages are available. List required packages with install commands:

````markdown
Install required package: `pip install pypdf`

```python
from pypdf import PdfReader
reader = PdfReader("file.pdf")
```
````
