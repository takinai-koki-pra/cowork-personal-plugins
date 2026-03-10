# ============================================
# Stage 1: Build the Evidence static site
# ============================================
FROM node:20-slim AS build

WORKDIR /app

# Install dependencies first (cache layer)
COPY package.json package-lock.json ./
RUN npm ci

# Copy source code
COPY . .

# Database credentials needed at build time only.
# Pass via --build-arg or Cloud Build substitutions.
# Example:
#   ARG EVIDENCE_SOURCE__mydb__host
#   ENV EVIDENCE_SOURCE__mydb__host=$EVIDENCE_SOURCE__mydb__host

# --- ADD YOUR SOURCE ARGS HERE ---
# ARG EVIDENCE_SOURCE__<source_name>__<option>
# ENV EVIDENCE_SOURCE__<source_name>__<option>=$EVIDENCE_SOURCE__<source_name>__<option>

# Run sources (queries databases) then build (generates static HTML)
RUN npm run sources && npm run build

# ============================================
# Stage 2: Serve with nginx
# ============================================
FROM nginxinc/nginx-unprivileged:1.27-alpine AS production

# Copy built static files
COPY --from=build --chown=nginx:nginx /app/build /usr/share/nginx/html

# Custom nginx config for Cloud Run (port 8080)
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
