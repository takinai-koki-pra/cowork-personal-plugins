# Cloudflare Pages Deployment

## Contents
- Prerequisites
- Deploy via Git integration
- Deploy via Wrangler CLI
- Cloudflare Access authentication
- Scheduled daily rebuild
- Custom domain

## Prerequisites

- Cloudflare account (free tier is sufficient)
- Evidence project pushed to GitHub or GitLab

## Deploy via Git Integration

The simplest method. Cloudflare Pages builds from your repository.

### Steps

1. Go to https://dash.cloudflare.com/
2. Select **Workers & Pages** → **Create** → **Pages** tab → **Connect to Git**
3. Authenticate with GitHub/GitLab and select the repository

### Build Configuration

| Setting | Value |
|---------|-------|
| Build command | `npm run sources && npm run build` |
| Build output directory | `build` |
| Root path | _(leave empty unless monorepo)_ |

### Environment Variables

Set database credentials in Cloudflare Pages dashboard:

**Pages** → **Settings** → **Environment variables**

Add each `EVIDENCE_SOURCE__<name>__<option>` variable.

Tip: Run `npm run dev` locally, visit `http://localhost:3000/settings#deploy` to see the exact variables needed, then copy them to Cloudflare.

### Auto Deploy

Cloudflare Pages automatically rebuilds on every push to the production branch.

## Deploy via Wrangler CLI

For CI/CD pipelines or manual deployment:

```bash
# Install Wrangler
npm install -g wrangler

# Build locally
npm run sources && npm run build

# Deploy
wrangler pages deploy build --project-name=evidence-dashboard
```

## Cloudflare Access Authentication

Restrict dashboard access to authorized users. Free for up to 50 users.

### Setup

1. Go to **Cloudflare Zero Trust** dashboard: https://one.dash.cloudflare.com/
2. Navigate to **Access** → **Applications** → **Add an application**
3. Select **Self-hosted**
4. Configure:
   - **Application domain**: your Pages URL (e.g., `evidence-dashboard.pages.dev`)
   - **Session duration**: 24 hours (recommended)

### Authentication Policy

Choose one:

**Email OTP (simplest):**
- Policy: Allow
- Include: Emails ending in `@yourcompany.com`
- Users receive a one-time code via email at login

**Google Workspace SSO:**
1. **Access** → **Settings** → **Authentication** → **Add new** → **Google**
2. Configure with Google OAuth Client ID and Secret
3. Create policy: Include → Login Methods → Google

**Entra ID (Microsoft 365) SSO:**
1. **Access** → **Settings** → **Authentication** → **Add new** → **Azure AD**
2. Configure with Azure AD Application ID, Client Secret, Directory ID
3. Create policy: Include → Login Methods → Azure AD

### Cost

| Users | Cost |
|-------|------|
| 1-50 | Free |
| 51+ | $7/user/month (全員分課金) |

## Scheduled Daily Rebuild

Cloudflare Pages has no built-in schedule. Use GitHub Actions with a deploy hook.

### Create Deploy Hook

**Pages** → **Settings** → **Builds & deployments** → **Deploy hooks** → **Add deploy hook**

- Name: `daily-rebuild`
- Branch: `main`

Copy the generated webhook URL.

### GitHub Actions Workflow

Create `.github/workflows/daily-rebuild.yml` in the Evidence project:

```yaml
name: Daily Evidence Rebuild
on:
  schedule:
    - cron: '0 21 * * *'  # 6:00 AM JST (21:00 UTC previous day)
  workflow_dispatch:        # Manual trigger

jobs:
  rebuild:
    runs-on: ubuntu-latest
    steps:
      - name: Trigger Cloudflare Pages rebuild
        run: |
          curl -X POST "${{ secrets.CLOUDFLARE_DEPLOY_HOOK }}"
```

Add `CLOUDFLARE_DEPLOY_HOOK` as a GitHub repository secret with the webhook URL.

## Custom Domain

1. **Pages** → **Custom domains** → **Set up a custom domain**
2. Enter your domain (e.g., `dashboard.yourcompany.com`)
3. Add the CNAME record to your DNS:
   ```
   dashboard.yourcompany.com → evidence-dashboard.pages.dev
   ```
4. Cloudflare handles SSL automatically
