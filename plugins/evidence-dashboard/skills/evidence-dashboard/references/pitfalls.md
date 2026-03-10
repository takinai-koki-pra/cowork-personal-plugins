# Evidence.dev Pitfalls & Solutions

## Critical

### Never edit `pages/+layout.svelte`

Evidence auto-generates `+layout.svelte` internally. Creating or modifying `pages/+layout.svelte` overrides it and will crash the app with cryptic Svelte compilation errors. If layout customization is needed, use `evidence.config.yaml` theme settings instead.

If a user's project is broken after layout edits: delete `pages/+layout.svelte` and restart.

### Japanese/Unicode characters in project path (Windows)

Evidence's child process spawning fails with exit code 3221226505 (STATUS_STACK_BUFFER_OVERRUN) when the project path contains non-ASCII characters. Always use ASCII-only paths:

```
Bad:  C:\Users\瀧内孝輝\evidence-project
Good: C:\Temp\evidence-project
```

### `npm run sources` is required before first `npm run dev`

Without running sources first, the dev server shows "Unable to load source manifest" and exits. Run `npm run sources` after:
- Initial project setup
- Adding/modifying data source files (CSV, SQL, connection.yaml)
- Changing connection.yaml settings

The dev server does NOT auto-detect source changes.

## Common Mistakes

### SQL query names must be unique per page

Each ` ```sql <name> ` block on a page must have a unique name. Duplicate names silently overwrite.

### Referencing queries from wrong source

Table references use the format `<source_name>.<table_name>`. The source name comes from `connection.yaml`'s `name` field, not the directory name (though they should match by convention).

### Component props: data vs value

- `data` prop takes a query result set (the SQL block name)
- `value` prop takes a column name from that result set

```markdown
<!-- Correct -->
<BigValue data={my_query} value=total_sales />

<!-- Wrong: passing column name to data -->
<BigValue data={total_sales} />
```

### Input filtering with LIKE

Dropdown/input filters use SQL `LIKE` with `%` as the "all" wildcard:

```markdown
<Dropdown data={options} name=filter value=category>
  <DropdownOption value="%" valueLabel="All"/>
</Dropdown>
```

```sql filtered_data
select * from mydata.table
where category like '${inputs.filter.value}'
```

The `%` default matches everything. Individual values match exactly.

### DataTable Column contentType gotchas

- `contentType=colorscale` needs `scaleMin` and `scaleMax` to look right
- `contentType=bar` needs `barColor` as an array: `barColor={["#3b82f6"]}`
- `contentType=badge` works best with low-cardinality categorical columns

### Grid + Group for side-by-side charts

Wrap each chart in `<Group>` inside `<Grid>`:

```markdown
<Grid cols=2>
<Group>
<BarChart ... />
</Group>
<Group>
<LineChart ... />
</Group>
</Grid>
```

Without `<Group>`, multiple elements in a grid cell stack incorrectly.

## Dev Mode Quirks

### Query preview boxes (gray boxes)

Dev mode shows collapsible gray boxes with query metadata (e.g., "12 records with 11 properties"). These do NOT appear in production builds (`npm run build`).

**Hiding in dev mode:**

The boxes are controlled by a `showQueries` key in localStorage (default: `true` in dev). To hide:

```js
// Browser DevTools console
localStorage.setItem("showQueries", "false")
// Then reload the page
```

**What does NOT work** (do not attempt these):

- `<style>` tags in markdown pages — Svelte scopes them, so `.over-container { display:none }` never reaches the component
- Editing `.evidence/template/src/app.css` — the global CSS does not override Svelte-scoped component styles
- Editing `node_modules/@evidence-dev/component-utilities/src/stores.js` to change the default — breaks SSR with `Cannot find module '__SERVER__/internal.js'` after restart

**For Playwright screenshots**, inject CSS at runtime:

```python
page.add_style_tag(content='.over-container { display: none !important; }')
```

**For client demos**, always use production build: `npm run build && npm run preview`.

### Hot reload scope

- Page content changes: instant hot reload
- `evidence.config.yaml` changes: requires dev server restart
- Source data changes: requires `npm run sources` + restart
- New pages: detected automatically (may need a browser refresh)

### Port conflicts

Default port is 3000. If already in use, Evidence picks the next available port. Check the terminal output for the actual URL.
