# Evidence.dev Component Reference

## Table of Contents

1. [Charts](#charts) — BarChart, LineChart, AreaChart, ScatterPlot, FunnelChart, Heatmap, SankeyDiagram, ECharts
2. [Data Display](#data-display) — BigValue, Value, DataTable
3. [Annotations](#annotations) — ReferenceLine, ReferenceArea, ReferencePoint
4. [UI Layout](#ui-layout) — Grid, Group, Tabs, Tab, Accordion, Alert, BigLink, Modal, Details
5. [Inputs](#inputs) — Dropdown, ButtonGroup, TextInput, DateRange, Slider
6. [Shared Chart Props](#shared-chart-props)

---

## Charts

### BarChart

```markdown
<BarChart
    data={query_name}
    x=column_x
    y=column_y
/>
```

| Prop | Type | Description |
|---|---|---|
| `data` | query | **Required.** Query result |
| `x` | string | **Required.** X-axis column |
| `y` | string/array | **Required.** Y-axis column(s). Array for multi-series: `y={["col1","col2"]}` |
| `series` | string | Column for color-coded series |
| `type` | string | `stacked` (default) or `grouped` |
| `swapXY` | bool | Horizontal bars |
| `labels` | bool | Show value labels on bars |
| `fillColor` | string | Single color override: `fillColor="#10b981"` |

### LineChart

```markdown
<LineChart data={query_name} x=month y=revenue markers=true/>
```

| Prop | Type | Description |
|---|---|---|
| `data` | query | **Required.** |
| `x` | string | **Required.** |
| `y` | string/array | **Required.** |
| `markers` | bool | Show data point markers |
| `lineType` | string | `solid`, `dashed`, `dotted` |
| `step` | bool | Step line chart |

### AreaChart

```markdown
<AreaChart data={query_name} x=month y={["revenue","cost"]}/>
```

Same props as LineChart plus:

| Prop | Type | Description |
|---|---|---|
| `fillOpacity` | number | 0-1, default ~0.7 |
| `type` | string | `stacked` (default) or `percent` |

### ScatterPlot

```markdown
<ScatterPlot data={query_name} x=height y=weight pointSize=8/>
```

| Prop | Type | Description |
|---|---|---|
| `x`, `y` | string | **Required.** Numeric columns |
| `series` | string | Color by category |
| `pointSize` | number | Dot size |

### FunnelChart

```markdown
<FunnelChart data={funnel_data} nameCol=stage valueCol=count/>
```

| Prop | Type | Description |
|---|---|---|
| `data` | query | **Required.** |
| `nameCol` | string | **Required.** Stage name column |
| `valueCol` | string | **Required.** Value column |
| `align` | string | `left`, `center`, `right` |
| `showPercent` | bool | Show percentage labels |

### Heatmap

```markdown
<Heatmap data={query_name} x=month y=category value=count/>
```

| Prop | Type | Description |
|---|---|---|
| `x`, `y` | string | **Required.** Axis columns |
| `value` | string | **Required.** Color intensity column |
| `colorScale` | array | Custom gradient: `colorScale={["#dbeafe","#1d4ed8"]}` |

### SankeyDiagram

```markdown
<SankeyDiagram data={flow_data} sourceCol=from targetCol=to valueCol=amount/>
```

| Prop | Type | Description |
|---|---|---|
| `sourceCol` | string | **Required.** Source node column |
| `targetCol` | string | **Required.** Target node column |
| `valueCol` | string | **Required.** Flow value column |
| `orient` | string | `horizontal` or `vertical` |

### ECharts (Custom)

Full Apache ECharts access for charts not covered by built-in components (pie, donut, radar, gauge, treemap, sunburst, etc.):

```markdown
<ECharts config={
    {
        series: [{
            type: 'pie',
            data: query_name.map(row => ({name: row.category, value: row.amount}))
        }]
    }
}/>
```

| Prop | Type | Description |
|---|---|---|
| `config` | object | **Required.** ECharts option object |

---

## Data Display

### BigValue

KPI card with optional comparison delta and sparkline.

```markdown
<BigValue
    data={query_name}
    value=total_revenue
    title="Total Revenue"
    fmt="jpy"
/>
```

| Prop | Type | Description |
|---|---|---|
| `data` | query | **Required.** |
| `value` | string | **Required.** Column to display |
| `title` | string | Card title |
| `fmt` | string | Format tag (see Formatting) |
| `comparison` | string | Column for delta comparison |
| `comparisonTitle` | string | Label for comparison |
| `sparkline` | string | Column for sparkline |

### Value

Inline formatted value within text:

```markdown
Total sales were <Value data={summary} column=total fmt="jpy"/>.
```

### DataTable

```markdown
<DataTable data={query_name} rows=all search=true>
    <Column id=client title="Client" wrap=true/>
    <Column id=revenue title="Revenue" fmt="jpy" align=right/>
    <Column id=status title="Status" contentType=badge/>
    <Column id=margin title="Margin" fmt="pct"
        contentType=colorscale
        scaleColor={["#fecaca","#fef08a","#bbf7d0"]}
        scaleMin=0 scaleMax=50/>
    <Column id=progress title="Progress" fmt="pct"
        contentType=bar
        barColor={["#3b82f6"]}/>
</DataTable>
```

**DataTable props:**

| Prop | Type | Description |
|---|---|---|
| `data` | query | **Required.** |
| `rows` | number/`all` | Rows per page. `all` shows everything |
| `search` | bool | Enable search box |
| `downloadable` | bool | Enable CSV download |
| `groupBy` | string | Group rows by column |

**Column props:**

| Prop | Type | Description |
|---|---|---|
| `id` | string | **Required.** Column name from query |
| `title` | string | Display header |
| `fmt` | string | Format tag |
| `align` | string | `left`, `center`, `right` |
| `wrap` | bool | Allow text wrapping |
| `contentType` | string | `badge`, `colorscale`, `bar`, `delta`, `sparkline`, `sparkarea`, `sparkbar`, `image`, `link`, `html` |
| `scaleColor` | array | Colors for colorscale: `{["red","yellow","green"]}` |
| `scaleMin/scaleMax` | number | Range for colorscale |
| `barColor` | array | Bar color: `{["#3b82f6"]}` (must be array) |

---

## Annotations

Nest inside any chart component. These add context lines, areas, and points.

### ReferenceLine

```markdown
<BarChart data={data} x=month y=revenue>
    <ReferenceLine y=1000000 label="Target" color=positive lineType=dashed/>
</BarChart>
```

| Prop | Type | Description |
|---|---|---|
| `x` or `y` | number | **Required (one).** Position |
| `label` | string | Text label |
| `labelPosition` | string | `aboveStart`, `aboveCenter`, `aboveEnd`, `belowStart`, etc. |
| `color` | string | Color name or hex. Semantic: `positive`, `negative`, `warning`, `info` |
| `lineType` | string | `solid`, `dashed`, `dotted` |

### ReferenceArea

```markdown
<LineChart data={data} x=month y=margin>
    <ReferenceArea yMin=30 yMax=50 label="Healthy Zone" color=positive/>
</LineChart>
```

| Prop | Type | Description |
|---|---|---|
| `xMin/xMax` or `yMin/yMax` | number | **Required (one pair).** Range bounds |
| `label` | string | Area label |
| `color` | string | Fill color |

### ReferencePoint

```markdown
<ReferencePoint x="2025-06" y=5000000 label="Launch" symbol=pin/>
```

---

## UI Layout

### Grid + Group

```markdown
<Grid cols=2>
<Group>
  <BarChart .../>
</Group>
<Group>
  <LineChart .../>
</Group>
</Grid>
```

| Prop | Type | Description |
|---|---|---|
| `cols` | number | 1-6 columns. Auto-stacks on mobile |
| `gap` | string | `none`, `sm`, `md` (default), `lg` |

Always wrap chart elements in `<Group>` when placing multiple items in one grid cell.

### Tabs + Tab

```markdown
<Tabs>
<Tab label="Overview">
  Content here...
</Tab>
<Tab label="Details">
  More content...
</Tab>
</Tabs>
```

| Prop | Type | Description |
|---|---|---|
| `id` | string | Persists selected tab in URL (optional) |
| `<Tab label>` | string | **Required.** Tab display name |

### Alert

```markdown
<Alert status="info">Important message here</Alert>
```

Status values: `info`, `success`, `warning`, `error`.

### BigLink

```markdown
<BigLink href="/team">Team Dashboard →</BigLink>
```

Navigation card with large click target.

### Details

```markdown
<Details title="Click to expand">
  Hidden content here.
</Details>
```

### Modal

```markdown
<Modal buttonText="Show Details">
  Content shown in popup.
</Modal>
```

---

## Inputs

All inputs create `inputs.<name>.value` and `inputs.<name>.label` for use in SQL queries.

### Dropdown

```markdown
<Dropdown data={categories} name=cat_filter value=category>
    <DropdownOption value="%" valueLabel="All Categories"/>
</Dropdown>
```

Use `LIKE '${inputs.cat_filter.value}'` in SQL. The `%` wildcard matches everything.

### ButtonGroup

```markdown
<ButtonGroup data={options} name=period value=period_name>
    <ButtonGroupItem value="%" valueLabel="All"/>
</ButtonGroup>
```

### TextInput

```markdown
<TextInput name=search_text/>
```

Use `LIKE '%${inputs.search_text.value}%'` for substring search.

### DateRange

```markdown
<DateRange name=date_filter start="2025-01-01" end="2026-12-31"/>
```

Creates `inputs.date_filter.start` and `inputs.date_filter.end`.

### Slider

```markdown
<Slider name=threshold min=0 max=100 step=5/>
```

---

## Shared Chart Props

These props work on BarChart, LineChart, AreaChart, ScatterPlot:

| Prop | Type | Description |
|---|---|---|
| `title` | string | Chart title |
| `chartAreaHeight` | number | Chart height in pixels (default ~250) |
| `xFmt` / `yFmt` | string | Axis format tags |
| `xMin/xMax/yMin/yMax` | number | Axis range override |
| `colorPalette` | array | Custom colors: `{["#1e3a5f","#2563eb"]}` |
| `renderer` | string | `canvas` (default) or `svg` |
| `downloadable` | bool | Show download button |

## Formatting Tags

Common format tags for `fmt`, `xFmt`, `yFmt` props:

| Tag | Example | Output |
|---|---|---|
| `num0` | 1234 | `1,234` |
| `num2` | 1234.5 | `1,234.50` |
| `pct` | 0.425 | `42.5%` |
| `pct0` | 0.425 | `43%` |
| `usd` | 1234 | `$1,234` |
| `jpy` | 1234 | `¥1,234` |
| `eur` | 1234 | `€1,234` |
| `mmm yyyy` | 2025-04-01 | `Apr 2025` |
| `yyyy-mm-dd` | date | `2025-04-01` |

Custom format: `fmt="#,##0,,M"` → millions with M suffix.
