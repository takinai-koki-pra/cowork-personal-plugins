# Evidence.dev Project Setup

## Table of Contents

1. [New Project](#new-project)
2. [Directory Structure](#directory-structure)
3. [Data Sources](#data-sources)
4. [Running the Project](#running-the-project)
5. [Theme Configuration](#theme-configuration)
6. [Deployment](#deployment)

---

## New Project

```bash
npx degit evidence-dev/template <project-name>
cd <project-name>
npm install
npm run sources   # Generate source data (required before first dev)
npm run dev       # Start dev server at http://localhost:3000
```

Japanese characters in the project path cause crashes on Windows. Use ASCII-only paths (e.g., `C:/Temp/my-dashboard`).

## Directory Structure

```
project/
├── pages/                    # Dashboard pages (Markdown + SQL)
│   ├── index.md              # Homepage (required)
│   ├── sales.md              # → /sales
│   └── team/
│       └── index.md          # → /team
├── sources/                  # Data source configurations
│   └── <source-name>/
│       ├── connection.yaml   # Connection config
│       └── *.sql or *.csv    # Queries or CSV files
├── components/               # Custom Svelte components (optional)
├── static/                   # Static assets
├── evidence.config.yaml      # Theme, plugins, appearance
├── package.json
└── .evidence/                # Auto-generated (do not edit)
```

Page routing follows the file system: `pages/clients/detail.md` → `/clients/detail`.

## Data Sources

### CSV (simplest, no external DB required)

```yaml
# sources/mydata/connection.yaml
name: mydata
type: csv
options: {}
```

Place `.csv` files alongside `connection.yaml`. Each CSV becomes a table:
`sources/mydata/sales.csv` → `mydata.sales` in SQL.

### DuckDB

```yaml
name: mydb
type: duckdb
options:
  filename: mydb.duckdb
```

### PostgreSQL

```yaml
name: prod
type: postgres
options:
  host: localhost
  port: 5432
  database: mydb
  user: ${POSTGRES_USER}
  password: ${POSTGRES_PASSWORD}
```

Environment variables use `${VAR_NAME}` syntax. Set them in `.env` (gitignored).

### SQL Query Files

Place `.sql` files in the source directory to define reusable queries:

```sql
-- sources/mydata/monthly_sales.sql
select
    date_trunc('month', order_date) as month,
    sum(amount) as total
from orders
group by 1
order by 1
```

This creates `mydata.monthly_sales` available in page SQL blocks.

### After Adding/Changing Sources

Always run `npm run sources` to regenerate the data manifest. The dev server does NOT auto-detect source changes.

## Running the Project

| Command | Purpose |
|---|---|
| `npm run sources` | Process data sources → generate parquet files |
| `npm run dev` | Start dev server (hot reload for pages, not sources) |
| `npm run build` | Production build (static HTML/JSON) |
| `npm run preview` | Preview production build locally |

Dev server hot-reloads page changes instantly. Source/config changes require restart.

## Theme Configuration

`evidence.config.yaml` controls appearance:

```yaml
appearance:
  default: light        # light, dark, or system
  switcher: true        # Show theme toggle

theme:
  colorPalettes:
    default:
      light: ["#1e3a5f", "#2563eb", "#0891b2", "#059669", "#d97706"]
      dark:  ["#60a5fa", "#38bdf8", "#34d399", "#fbbf24", "#f87171"]
  colors:
    primary:
      light: "#1e3a5f"
      dark: "#60a5fa"
    accent:
      light: "#0891b2"
      dark: "#22d3ee"
    base:
      light: "#f8fafc"
      dark: "#0f172a"
    info:      { light: "#0284c7", dark: "#38bdf8" }
    positive:  { light: "#16a34a", dark: "#4ade80" }
    warning:   { light: "#d97706", dark: "#fbbf24" }
    negative:  { light: "#dc2626", dark: "#f87171" }
```

Color tokens: `primary` (brand), `accent` (highlights), `base` (background/text), `info`/`positive`/`warning`/`negative` (semantic).

## Deployment

Evidence builds to static files. No server runtime needed.

```bash
npm run build
# Output in build/ directory — deploy to any static host
```

Compatible with: Vercel, Netlify, Cloudflare Pages, Azure Static Web Apps, S3+CloudFront.

For authenticated access, use the hosting platform's auth layer (e.g., Cloudflare Access, Azure AD).
