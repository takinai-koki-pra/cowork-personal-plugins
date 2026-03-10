# GCP Cloud Run Deployment

## Contents
- Prerequisites
- Initial setup
- Generate deployment files
- Build and deploy
- IAP authentication
- Scheduled daily rebuild
- Custom domain
- Troubleshooting

## Prerequisites

User must complete these manually (cannot be automated):

1. **GCP project** exists with billing enabled
2. **OAuth consent screen** configured in GCP Console → APIs & Services → OAuth consent screen
3. **gcloud CLI** authenticated: `gcloud auth login`

Verify:
```bash
gcloud config get-value project
gcloud auth list
```

## Initial Setup

Enable required APIs:

```bash
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  iap.googleapis.com \
  cloudscheduler.googleapis.com
```

Create Artifact Registry repository (first time only):

```bash
gcloud artifacts repositories create evidence-dashboards \
  --repository-format=docker \
  --location=asia-northeast1 \
  --description="Evidence.dev dashboard images"
```

## Generate Deployment Files

Copy these template files from `assets/` to the Evidence project root:

1. `Dockerfile` — multi-stage build (Node.js → nginx)
2. `nginx.conf` — static file serving on port 8080
3. `.dockerignore` — exclude node_modules, .git, etc.
4. `cloudbuild.yaml` — automated build pipeline

Customize `cloudbuild.yaml`:
- Replace `PROJECT_ID` with actual GCP project ID
- Replace `REGION` with target region (default: `asia-northeast1`)
- Add `EVIDENCE_SOURCE__*` substitutions for database credentials

## Build and Deploy

### Option A: Cloud Build (recommended)

```bash
gcloud builds submit \
  --config cloudbuild.yaml \
  --substitutions=_REGION=asia-northeast1
```

Cloud Build reads the Dockerfile, builds the image, pushes to Artifact Registry, and deploys to Cloud Run.

### Option B: Manual build + deploy

```bash
# Build
IMAGE=asia-northeast1-docker.pkg.dev/PROJECT_ID/evidence-dashboards/APP_NAME:latest

docker build \
  --build-arg EVIDENCE_SOURCE__mydb__host=your-db-host \
  --build-arg EVIDENCE_SOURCE__mydb__user=your-user \
  --build-arg EVIDENCE_SOURCE__mydb__password=your-password \
  --build-arg EVIDENCE_SOURCE__mydb__database=your-db \
  -t $IMAGE .

# Push
docker push $IMAGE

# Deploy
gcloud run deploy APP_NAME \
  --image $IMAGE \
  --platform managed \
  --region asia-northeast1 \
  --port 8080 \
  --no-allow-unauthenticated
```

Use `--no-allow-unauthenticated` to require IAP authentication.

## IAP Authentication

IAP (Identity-Aware Proxy) restricts access to Google Workspace users. Free, no per-user cost.

### Enable IAP on Cloud Run

```bash
# Get the Cloud Run service URL
SERVICE_URL=$(gcloud run services describe APP_NAME \
  --region asia-northeast1 \
  --format 'value(status.url)')

# Create a backend service for IAP
# Note: Cloud Run IAP requires a load balancer setup
gcloud compute backend-services create evidence-backend \
  --global \
  --load-balancing-scheme=EXTERNAL_MANAGED

# Enable IAP on the backend
gcloud iap web enable --resource-type=backend-services \
  --service=evidence-backend
```

### Grant Access

Allow specific users or groups:

```bash
# Allow a Google Workspace domain
gcloud iap web add-iam-policy-binding \
  --resource-type=backend-services \
  --service=evidence-backend \
  --member="domain:yourcompany.com" \
  --role="roles/iap.httpsResourceAccessor"

# Or allow specific users
gcloud iap web add-iam-policy-binding \
  --resource-type=backend-services \
  --service=evidence-backend \
  --member="user:someone@yourcompany.com" \
  --role="roles/iap.httpsResourceAccessor"
```

### Alternative: Simple IAM (no load balancer)

For simpler setups without a load balancer, use Cloud Run's built-in IAM:

```bash
# Deploy with --no-allow-unauthenticated
gcloud run deploy APP_NAME \
  --image $IMAGE \
  --region asia-northeast1 \
  --no-allow-unauthenticated

# Grant invoker role to specific users
gcloud run services add-iam-policy-binding APP_NAME \
  --region asia-northeast1 \
  --member="domain:yourcompany.com" \
  --role="roles/run.invoker"
```

Users access via `gcloud run services proxy` or Cloud Run's built-in auth. For browser access without gcloud, full IAP + load balancer setup is needed.

## Scheduled Daily Rebuild

Use Cloud Scheduler to trigger Cloud Build daily:

### Create Cloud Build trigger

```bash
gcloud builds triggers create manual \
  --name=evidence-daily-build \
  --build-config=cloudbuild.yaml \
  --repo=REPO_URL \
  --branch=main \
  --substitutions=_REGION=asia-northeast1
```

### Schedule with Cloud Scheduler

```bash
# Create service account for scheduler
gcloud iam service-accounts create evidence-scheduler \
  --display-name="Evidence Build Scheduler"

# Grant Cloud Build trigger permission
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:evidence-scheduler@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudbuild.builds.editor"

# Create daily schedule (6:00 AM JST)
gcloud scheduler jobs create http evidence-daily-rebuild \
  --schedule="0 6 * * *" \
  --time-zone="Asia/Tokyo" \
  --uri="https://cloudbuild.googleapis.com/v1/projects/PROJECT_ID/triggers/TRIGGER_ID:run" \
  --http-method=POST \
  --body="{\"branchName\":\"main\"}" \
  --oauth-service-account-email=evidence-scheduler@PROJECT_ID.iam.gserviceaccount.com
```

## Custom Domain

```bash
gcloud run domain-mappings create \
  --service APP_NAME \
  --domain dashboard.yourcompany.com \
  --region asia-northeast1
```

Follow the DNS verification instructions output by the command.

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Build fails "manifest not found" | `npm run sources` not executed | Add `npm run sources` before `npm run build` in Dockerfile |
| Container exits immediately | nginx not in foreground | Ensure `daemon off;` in CMD |
| 404 on all pages | Wrong build output path | Check `COPY --from=build /app/build` matches actual output dir |
| Cloud Run returns 403 | IAM not configured | Grant `roles/run.invoker` to users |
| Slow cold starts | Image too large | Use `nginx:alpine`, add `.dockerignore` |
