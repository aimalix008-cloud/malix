# Market Broker CRM

AI-powered market intelligence CRM for WhatsApp, marketplaces, price spikes, shortages, and deal brokering.

## Stack
- **Frontend**: React (artifact) / Next.js
- **Backend**: FastAPI (Python)
- **Database**: PostgreSQL
- **Queue**: Redis
- **AI**: OpenAI GPT-4o-mini (extraction, scoring, outreach)
- **Messaging**: WhatsApp Business Platform
- **Marketplace**: eBay Browse API

## Quick Start

### 1. Clone and configure
```bash
cp .env.example .env
# Fill in your API keys in .env
```

### 2. Start infrastructure
```bash
docker compose -f infra/docker-compose.yml up -d db redis
```

### 3. Install and run backend
```bash
cd backend
pip install -r requirements.txt
python scripts/setup_db.py
uvicorn app.main:app --reload --port 8000
```

### 4. Test it
```bash
curl http://localhost:8000/health
# → {"status": "ok"}

curl -X POST http://localhost:8000/opportunities \
  -H "Content-Type: application/json" \
  -d '{"title": "iPhone 15 bulk buy", "type": "buy_request", "raw_text": "Looking to buy 500 iPhone 15 Pro units ASAP, paying $900 each cash"}'
```

## Core API Routes
| Method | Route | Description |
|--------|-------|-------------|
| GET | /health | Health check |
| POST | /webhooks/whatsapp | WhatsApp webhook |
| GET | /opportunities | List all opportunities |
| POST | /opportunities | Create + AI-score opportunity |
| GET | /opportunities/{id} | Get single opportunity |
| POST | /scoring | Re-score any data |
| POST | /outreach | Draft outreach message |
| POST | /research | Extract structured data |

## WhatsApp Setup
1. Create WhatsApp Business Account at developers.facebook.com
2. Get your PHONE_NUMBER_ID and ACCESS_TOKEN
3. Set webhook URL: `https://yourdomain.com/webhooks/whatsapp`
4. Set verify token to match WHATSAPP_VERIFY_TOKEN in .env

## eBay Setup  
1. Create app at developer.ebay.com → get CLIENT_ID/SECRET
2. Set scopes: `https://api.ebay.com/oauth/api_scope`

## Opportunity Scoring (0-100)
| Score | Action |
|-------|--------|
| 85-100 | Call now |
| 70-84 | Strong opportunity |
| 50-69 | Review |
| <50 | Low priority |

## Architecture
```
WhatsApp → Webhook → Extract (AI) → Score (AI) → Match → CRM → Outreach (AI)
eBay → Connector → Normalize → Price Surge Detection → Alert
Public Sources → Ingest → Trend Detection → Opportunity
```
