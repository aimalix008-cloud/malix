#!/usr/bin/env bash
# Market Broker CRM — Full Deployment Script
# Usage: bash scripts/deploy.sh [local|railway|vercel|all]
# Requires: docker, python3, pip, node, npm

set -e
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
OK="✅"; FAIL="❌"; WARN="⚠️ "; INFO="ℹ️ "

MODE="${1:-local}"

log()  { echo -e "${BLUE}[CRM]${NC} $1"; }
ok()   { echo -e "${GREEN}${OK} $1${NC}"; }
warn() { echo -e "${YELLOW}${WARN} $1${NC}"; }
fail() { echo -e "${RED}${FAIL} $1${NC}"; exit 1; }

# ─── VALIDATE ENV ─────────────────────────────────────────────────────────────
validate_env() {
  log "Validating environment variables..."
  REQUIRED_KEYS=("OPENAI_API_KEY" "DATABASE_URL" "WHATSAPP_VERIFY_TOKEN")
  MISSING=()
  for key in "${REQUIRED_KEYS[@]}"; do
    [[ -z "${!key}" ]] && MISSING+=("$key")
  done
  if [[ ${#MISSING[@]} -gt 0 ]]; then
    warn "Missing required env vars: ${MISSING[*]}"
    warn "Copy .env.example to .env and fill in the values."
    warn "Continuing anyway — some features will be disabled."
  else
    ok "All required env vars present"
  fi
}

# ─── LOCAL SETUP ──────────────────────────────────────────────────────────────
setup_local() {
  log "Setting up local environment..."

  # Check .env
  if [[ ! -f .env ]]; then
    cp .env.example .env
    warn ".env created from template — fill in your API keys before running"
  fi

  # Load env
  set -a; source .env 2>/dev/null || true; set +a
  validate_env

  # Infrastructure
  log "Starting PostgreSQL and Redis..."
  docker compose -f infra/docker-compose.yml up -d db redis
  sleep 3
  ok "Database and Redis started"

  # Backend
  log "Installing backend dependencies..."
  cd backend
  pip install -r requirements.txt -q
  ok "Backend deps installed"

  log "Creating database tables..."
  PYTHONPATH=. python scripts/setup_db.py
  ok "Database ready"

  log "Starting backend server..."
  uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
  BACKEND_PID=$!
  sleep 3

  # Health check
  if curl -sf http://localhost:8000/health > /dev/null; then
    ok "Backend running at http://localhost:8000"
  else
    fail "Backend health check failed"
  fi

  cd ..

  # Frontend
  log "Installing frontend dependencies..."
  cd frontend
  if [[ ! -f .env.local ]]; then
    cp .env.local.example .env.local 2>/dev/null || echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
  fi
  npm install -q
  ok "Frontend deps installed"

  log "Starting frontend..."
  npm run dev &
  FRONTEND_PID=$!
  sleep 4
  cd ..

  # Smoke tests
  log "Running smoke tests..."
  python scripts/smoke_test.py && ok "All smoke tests passed" || warn "Some smoke tests failed — check output above"

  echo ""
  echo -e "${GREEN}════════════════════════════════════════${NC}"
  echo -e "${GREEN}  Market Broker CRM — RUNNING LOCALLY  ${NC}"
  echo -e "${GREEN}════════════════════════════════════════${NC}"
  echo ""
  echo -e "  Frontend:  ${BLUE}http://localhost:3000/dashboard${NC}"
  echo -e "  Backend:   ${BLUE}http://localhost:8000/docs${NC}"
  echo -e "  Health:    ${BLUE}http://localhost:8000/health${NC}"
  echo ""
  echo "Press Ctrl+C to stop all services."
  wait $BACKEND_PID $FRONTEND_PID
}

# ─── RAILWAY (BACKEND) ────────────────────────────────────────────────────────
deploy_railway() {
  log "Deploying backend to Railway..."
  command -v railway &>/dev/null || fail "Railway CLI not found. Install: npm install -g @railway/cli"

  railway login
  railway init
  log "Setting environment variables..."
  railway vars set \
    OPENAI_API_KEY="${OPENAI_API_KEY}" \
    WHATSAPP_VERIFY_TOKEN="${WHATSAPP_VERIFY_TOKEN}" \
    WHATSAPP_ACCESS_TOKEN="${WHATSAPP_ACCESS_TOKEN}" \
    WHATSAPP_PHONE_NUMBER_ID="${WHATSAPP_PHONE_NUMBER_ID}" \
    EBAY_CLIENT_ID="${EBAY_CLIENT_ID}" \
    EBAY_CLIENT_SECRET="${EBAY_CLIENT_SECRET}"

  railway up --detach
  BACKEND_URL=$(railway domain 2>/dev/null || echo "check Railway dashboard")
  ok "Backend deployed: ${BACKEND_URL}"
  echo "${BACKEND_URL}" > .railway_url
}

# ─── VERCEL (FRONTEND) ────────────────────────────────────────────────────────
deploy_vercel() {
  log "Deploying frontend to Vercel..."
  command -v vercel &>/dev/null || fail "Vercel CLI not found. Install: npm install -g vercel"

  BACKEND_URL="${1:-$(cat .railway_url 2>/dev/null)}"
  [[ -z "$BACKEND_URL" ]] && fail "Provide backend URL: bash deploy.sh vercel https://your-backend.railway.app"

  cd frontend
  echo "NEXT_PUBLIC_API_URL=${BACKEND_URL}" > .env.production
  vercel --prod --yes
  FRONTEND_URL=$(vercel ls --scope . 2>/dev/null | grep production | head -1 | awk '{print $2}')
  ok "Frontend deployed: https://${FRONTEND_URL}"
  cd ..
}

# ─── FULL CLOUD DEPLOY ────────────────────────────────────────────────────────
deploy_all() {
  log "Full cloud deployment (Railway + Vercel)..."
  set -a; source .env; set +a
  deploy_railway
  BACKEND_URL=$(cat .railway_url)
  deploy_vercel "$BACKEND_URL"

  echo ""
  echo -e "${GREEN}════════════════════════════════════════════${NC}"
  echo -e "${GREEN}  Market Broker CRM — DEPLOYED TO CLOUD   ${NC}"
  echo -e "${GREEN}════════════════════════════════════════════${NC}"
  echo ""
  echo -e "  Backend:  ${BLUE}${BACKEND_URL}${NC}"
  echo -e "  Docs:     ${BLUE}${BACKEND_URL}/docs${NC}"
  echo -e "  WhatsApp webhook: ${BLUE}${BACKEND_URL}/webhooks/whatsapp${NC}"
  echo ""
}

# ─── ENTRY POINT ──────────────────────────────────────────────────────────────
case "$MODE" in
  local)   setup_local   ;;
  railway) set -a; source .env; set +a; deploy_railway ;;
  vercel)  set -a; source .env; set +a; deploy_vercel "$2" ;;
  all)     set -a; source .env; set +a; deploy_all ;;
  *)       echo "Usage: $0 [local|railway|vercel <backend-url>|all]"; exit 1 ;;
esac
