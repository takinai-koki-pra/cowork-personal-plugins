---
name: evidence-deployer
description: |
  Deploys Evidence.dev BI dashboards to GCP Cloud Run (with IAP authentication) or Cloudflare Pages (with Access authentication). Generates Dockerfile, configures nginx, sets up scheduled daily builds, and enables SSO-based access control. Use when user says "Evidence デプロイ", "ダッシュボードをデプロイ", "Cloud Run にデプロイ", "Cloudflare Pages にデプロイ", "deploy evidence", "deploy dashboard", "IAP設定", "デプロイ設定", "ダッシュボード公開", "Evidence本番環境", or wants to deploy an Evidence.dev project to production.
---

# Evidence.dev Deployer

Deploy Evidence.dev dashboards to production. Two targets supported:

| Target | Best for | Auth | Cost (100 users) |
|--------|----------|------|-------------------|
| **GCP Cloud Run** | 50+ users, Google Workspace orgs | IAP (free, unlimited) | ほぼ無料 |
| **Cloudflare Pages** | <50 users, quick setup | Access (free up to 50) | 無料 |

## Workflow

### Step 1: Choose Target

Ask the user which platform. Decision guide:

- **GCP Cloud Run** if: 50+ users, Google Workspace, need IAP, existing GCP project
- **Cloudflare Pages** if: <50 users, fastest setup, no GCP

Read the corresponding reference file:
- GCP → [references/gcp-cloud-run.md](references/gcp-cloud-run.md)
- Cloudflare → [references/cloudflare-pages.md](references/cloudflare-pages.md)

### Step 2: Verify Prerequisites

Confirm the Evidence.dev project exists and builds locally:

```bash
cd <project-dir>
npm run sources && npm run build
```

If `build/` directory is generated, the project is ready for deployment.

### Step 3: Deploy

Follow the platform-specific reference file. Each covers:
1. Asset file generation (Dockerfile, nginx.conf, cloudbuild.yaml as needed)
2. Initial deployment
3. Authentication setup
4. Scheduled daily rebuild

### Step 4: Verify

After deployment, confirm:

- [ ] Dashboard loads in browser
- [ ] Authentication blocks unauthorized users
- [ ] All pages render correctly (spot-check 2-3 pages)

## Asset Templates

Templates are in `assets/`. Copy and customize per project:

| File | Used by | Purpose |
|------|---------|---------|
| `Dockerfile` | GCP | Multi-stage build: Node → nginx |
| `nginx.conf` | GCP | Static file serving on port 8080 |
| `cloudbuild.yaml` | GCP | Automated build + deploy pipeline |
| `.dockerignore` | GCP | Exclude unnecessary files from image |

## Environment Variables

Evidence uses double-underscore notation for data source credentials:

```
EVIDENCE_SOURCE__<source_name>__<option_name>
```

Examples:
- `EVIDENCE_SOURCE__mydb__host=db.example.com`
- `EVIDENCE_SOURCE__mydb__user=readonly`
- `EVIDENCE_SOURCE__mydb__password=secret`
- `EVIDENCE_SOURCE__mydb__database=analytics`

These are **build-time only** — the static site does not query DBs at runtime.

## Pitfalls

- **Credentials are build-time, not runtime.** Pass via `--build-arg` (GCP) or environment variables (Cloudflare). The deployed static site contains no credentials.
- **Windows project paths:** If the Evidence project is in a Unicode path, copy to `C:/Temp/` before building.
- **`npm run sources` is mandatory** before `npm run build`. Without it, the build fails with "manifest not found".
