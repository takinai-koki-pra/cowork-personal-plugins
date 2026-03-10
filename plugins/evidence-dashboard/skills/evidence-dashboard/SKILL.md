---
name: evidence-dashboard
description: |
  Creates and manages Evidence.dev BI dashboards — code-as-dashboard framework where Markdown + SQL generates interactive charts, tables, and KPI cards. Handles project scaffolding, page creation, data source setup, theme configuration, and component composition. Use when user says "Evidence", "evidence.dev", "BIダッシュボード", "SQLダッシュボード", "ダッシュボードを作って", "dashboard", "evidence dashboard", "KPIカード", "データ可視化", or wants to create interactive data visualizations from SQL queries. Also use when user references Evidence.dev components like BigValue, BarChart, DataTable, or asks about evidence.config.yaml.
---

# Evidence.dev Dashboard

Evidence.dev turns Markdown + SQL into interactive BI dashboards. No frontend code needed — write SQL in fenced code blocks, reference results in chart/table components.

## Workflow

### 1. New Project

Read [references/project-setup.md](references/project-setup.md) for full setup steps.

```bash
npx degit evidence-dev/template <project-name>
cd <project-name> && npm install
```

On Windows, use ASCII-only paths (e.g., `C:/Temp/dashboard`). Unicode paths crash Evidence.

### 2. Data Sources

Create `sources/<name>/connection.yaml` + data files:

**CSV (simplest):**
```yaml
name: mydata
type: csv
options: {}
```
Place `.csv` files alongside. Each becomes `mydata.<filename>` in SQL.

**After any source change:** `npm run sources` (dev server does not auto-detect).

### 3. Dashboard Pages

Each `.md` file in `pages/` becomes a route. Pages combine SQL queries with components.

**Page template:**

```markdown
---
title: Page Title
---

# Heading

` ``sql query_name
select column1, sum(column2) as total
from source.table
group by column1
order by total desc
` ``

<BarChart data={query_name} x=column1 y=total title="My Chart"/>
```

SQL blocks: ` ```sql <unique_name> ` — name becomes the data reference.
Components: HTML-like tags referencing query results via `data={query_name}`.

### 4. Component Selection Guide

| Goal | Component | Key props |
|---|---|---|
| KPI number | `BigValue` | `data`, `value`, `title`, `fmt`, `comparison` |
| Trend over time | `LineChart` / `AreaChart` | `data`, `x`, `y`, `markers` |
| Compare categories | `BarChart` | `data`, `x`, `y`, `swapXY`, `type=grouped` |
| Data grid | `DataTable` | `data`, `rows=all`, `search=true` + `Column` children |
| Filter controls | `Dropdown` | `data`, `name`, `value` + SQL `LIKE` |
| Side-by-side layout | `Grid` + `Group` | `cols=2` |
| Tabbed sections | `Tabs` + `Tab` | `label` |
| Target/threshold line | `ReferenceLine` | `y=value`, `label`, `color`, `lineType=dashed` |
| Highlighted range | `ReferenceArea` | `yMin`, `yMax`, `label`, `color` |
| Pie/Donut/Radar/Gauge | `ECharts` | `config` (full ECharts option object) |
| Navigation card | `BigLink` | `href` |

Read [references/components.md](references/components.md) for full props and examples.

### 5. Interactive Filtering

```markdown
` ``sql options
select distinct category from mydata.table order by category
` ``

<Dropdown data={options} name=cat_filter value=category>
    <DropdownOption value="%" valueLabel="All"/>
</Dropdown>

` ``sql filtered
select * from mydata.table
where category like '${inputs.cat_filter.value}'
` ``

<DataTable data={filtered} rows=all/>
```

`%` as default matches everything. Input values bind via `${inputs.<name>.value}`.

### 6. DataTable Styling

Column `contentType` options for rich tables:

```markdown
<DataTable data={query} rows=all>
    <Column id=name title="Name" wrap=true/>
    <Column id=revenue title="Revenue" fmt="jpy" align=right
        contentType=colorscale
        scaleColor={["#dbeafe","#1d4ed8"]}/>
    <Column id=status title="Status" contentType=badge/>
    <Column id=progress title="Progress" fmt="pct"
        contentType=bar barColor={["#3b82f6"]}/>
</DataTable>
```

### 7. Theme

Edit `evidence.config.yaml` for colors. Key tokens: `primary` (brand), `accent` (highlights), `base` (background), `positive`/`negative`/`warning`/`info` (semantic).

Read [references/project-setup.md](references/project-setup.md) § Theme Configuration for full config.

### 8. Run & Build

```bash
npm run sources   # Process data (required after source changes)
npm run dev       # Dev server at localhost:3000 (shows query debug boxes)
npm run build     # Static production build (clean, no debug boxes)
npm run preview   # Preview production build locally
```

**Important:** Dev mode shows gray query preview boxes for every SQL block. These are not removable via CSS or page-level `<style>` (Svelte scoping). Use `npm run build && npm run preview` for demos and screenshots.

### 9. Self-Review with Playwright

**MANDATORY: ユーザーにダッシュボードを提示する前に、必ず Playwright で全ページのスクリーンショットを撮って自分で確認すること。** 目視確認なしに「できました」と報告してはならない。

Production build でレビューする（dev mode のクエリボックスに惑わされないため）:

```python
from playwright.sync_api import sync_playwright
import time, subprocess, re

# 1. Build & start preview server
subprocess.run(["npm", "run", "build"], cwd=PROJECT_DIR, check=True)
proc = subprocess.Popen(
    ["npm", "run", "preview"],
    cwd=PROJECT_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
)
# Wait for server and extract URL
url = None
for line in proc.stdout:
    m = re.search(r"http://localhost:\d+", line)
    if m:
        url = m.group()
        break

# 2. Screenshot each page
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    for route in ["/", "/detail"]:  # list all page routes
        page.goto(f"{url}{route}", wait_until="networkidle", timeout=30000)
        time.sleep(2)
        page.screenshot(path=f"screenshot_{route.strip('/') or 'index'}.png", full_page=True)
    browser.close()

proc.terminate()
```

**レビュー観点:**

- [ ] ページがエラーなく表示されている（白画面・スタックトレースがない）
- [ ] KPI カードに正しい数値が入っている（null や 0 でない）
- [ ] テーブルにデータが表示されている（空テーブルでない）
- [ ] チャートが描画されている（空白エリアでない）
- [ ] フィルター・ドロップダウンが存在する
- [ ] クエリプレビューボックス（灰色の箱）が表示されていない（production build なら出ないはず）
- [ ] 日本語テキストが文字化けしていない

問題を発見したら修正 → 再 build → 再スクショで確認してからユーザーに報告する。

## Checklist

Before delivering a dashboard:

- [ ] All SQL query names are unique per page
- [ ] `npm run sources` executed after data changes
- [ ] Tables reference correct source: `<source_name>.<table_name>`
- [ ] `contentType=bar` uses array: `barColor={["#hex"]}`
- [ ] Charts in Grid wrapped with `<Group>`
- [ ] No edits to `pages/+layout.svelte` (causes crashes)
- [ ] **Self-review: Playwright で production build のスクショを撮り、目視確認済み**

## Pitfalls

Read [references/pitfalls.md](references/pitfalls.md) for the full list. Critical ones:

- **Never create or edit `pages/+layout.svelte`** — crashes the entire app
- **Windows: ASCII-only project paths** — Unicode paths cause exit code 3221226505
- **Always `npm run sources` before first `npm run dev`** — otherwise "manifest not found"
