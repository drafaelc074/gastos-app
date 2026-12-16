
#!/usr/bin/env bash
set -Eeuo pipefail

cd /home/ubuntu/gastos-app

BACKUP_DIR="/home/ubuntu/gastos-app-backups"

umask 077

on_error() {
  local exit_code=$?

  echo "ERROR: Deployment failed"
  echo "Exit code: $exit_code"

  docker compose ps -a || true

  docker compose logs --tail=50 \
    backend frontend worker || true

  exit "$exit_code"
}

trap on_error ERR


# ==========================================
# VALIDATE GIT
# ==========================================

echo "==> Checking Git working tree"

if [[ -n "$(git status --porcelain)" ]]; then
  echo "ERROR: uncommitted changes found"
  exit 1
fi

DEPLOY_SHA="${1:-}"

if [[ ! "$DEPLOY_SHA" =~ ^[0-9a-fA-F]{40}$ ]]; then
  echo "ERROR: Valid 40-character commit SHA required"
  exit 1
fi

echo "==> Updating repository"

git fetch origin main

CURRENT_MAIN_SHA="$(git rev-parse origin/main)"

if [[ "$DEPLOY_SHA" != "$CURRENT_MAIN_SHA" ]]; then
  echo "ERROR: Deployment skipped."
  echo "Requested: $DEPLOY_SHA"
  echo "Current main: $CURRENT_MAIN_SHA"
  exit 1
fi

git checkout --detach "$DEPLOY_SHA"

echo "==> Deploying commit: $DEPLOY_SHA"


# ==========================================
# BUILD DOCKER IMAGES
# ==========================================

echo "==> Validating Docker Compose"

docker compose config --quiet

echo "==> Building Docker images"

docker compose build backend frontend worker


# ==========================================
# POSTGRESQL
# ==========================================

echo "==> Checking PostgreSQL"

docker compose up -d --wait \
  --wait-timeout 90 postgres

echo "==> PostgreSQL ready"


# ==========================================
# VALIDATE ALEMBIC BASELINE
# ==========================================

echo "==> Checking Alembic version table"

ALEMBIC_TABLE="$(docker compose exec -T postgres \
  sh -c 'psql -v ON_ERROR_STOP=1 \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -Atc "SELECT to_regclass('\''public.alembic_version'\'');"')"

if [[ -z "$ALEMBIC_TABLE" ]]; then
  echo "ERROR: Alembic version table not found"
  echo "Database baseline must be verified manually"
  exit 1
fi

docker compose run --rm --no-deps -T --interactive=false \
  backend alembic current


# ==========================================
# STOP APPLICATION
# ==========================================

echo "==> Stopping application services"

docker compose stop frontend backend worker


# ==========================================
# DATABASE BACKUP
# ==========================================

echo "==> Creating PostgreSQL backup"

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
SHORT_SHA="${DEPLOY_SHA:0:7}"

BACKUP_FILE="$BACKUP_DIR/gastos_${TIMESTAMP}_${SHORT_SHA}.dump"
TEMP_BACKUP="${BACKUP_FILE}.tmp"

docker compose exec -T postgres \
  sh -c 'pg_dump \
    -U "$POSTGRES_USER" \
    -d "$POSTGRES_DB" \
    -Fc' > "$TEMP_BACKUP"

if [[ ! -s "$TEMP_BACKUP" ]]; then
  echo "ERROR: Database backup is empty"
  exit 1
fi

echo "==> Validating backup archive"

docker compose exec -T postgres \
  pg_restore --list < "$TEMP_BACKUP" > /dev/null

mv "$TEMP_BACKUP" "$BACKUP_FILE"

echo "==> Backup successfully created"
echo "$BACKUP_FILE"


# ==========================================
# DATABASE MIGRATIONS
# ==========================================

echo "==> Applying Alembic migrations"

docker compose run --rm --no-deps -T --interactive=false \
  backend alembic upgrade head

echo "==> Checking migration version"

docker compose run --rm --no-deps -T --interactive=false \
  backend alembic current

echo "==> Checking database consistency"

docker compose run --rm --no-deps -T --interactive=false \
  backend alembic check


# ==========================================
# START BACKEND
# ==========================================

echo "==> Starting backend"

docker compose up -d --no-build \
  --no-deps backend

echo "==> Checking backend health"

BACKEND_READY=false

for i in $(seq 1 30); do

  if curl -fsS --max-time 5 \
    http://127.0.0.1:8000/health > /dev/null; then

    BACKEND_READY=true

    echo "Backend healthy"

    break
  fi

  sleep 2
done

if [[ "$BACKEND_READY" != "true" ]]; then
  echo "ERROR: Backend healthcheck failed"
  exit 1
fi


# ==========================================
# START FRONTEND
# ==========================================

echo "==> Starting frontend"

docker compose up -d --no-build \
  --no-deps frontend

FRONTEND_READY=false

for i in $(seq 1 30); do

  if curl -fsS --max-time 5 \
    http://127.0.0.1:3000/login > /dev/null; then

    FRONTEND_READY=true

    echo "Frontend healthy"

    break
  fi

  sleep 2
done

if [[ "$FRONTEND_READY" != "true" ]]; then
  echo "ERROR: Frontend healthcheck failed"
  exit 1
fi


# ==========================================
# START WORKER
# ==========================================

echo "==> Starting recurring transactions worker"

docker compose up -d --no-build \
  --no-deps --force-recreate worker

WORKER_READY=false

for i in $(seq 1 30); do

  if docker compose ps \
    --status running \
    --services | grep -Fxq worker; then

    WORKER_LOGS="$(docker compose logs \
      --no-color worker 2>&1)"

    if grep -Fq \
      "Processamento concluido:" <<< "$WORKER_LOGS"; then

      WORKER_READY=true

      echo "Worker healthy"

      break
    fi

  fi

  sleep 2
done

if [[ "$WORKER_READY" != "true" ]]; then
  echo "ERROR: Worker validation failed"
  docker compose logs --tail=50 worker
  exit 1
fi


# ==========================================
# DEPLOYMENT SUMMARY
# ==========================================

echo "==> Docker services"

docker compose ps

echo "==> Worker logs"

docker compose logs --tail=10 worker

echo "==> Deployment successful"

echo "Commit: $(git rev-parse --short HEAD)"
echo "Database backup: $BACKUP_FILE"
