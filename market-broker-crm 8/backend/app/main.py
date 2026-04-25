from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.health import router as health_router
from app.api.routes.webhooks_whatsapp import router as whatsapp_router
from app.api.routes.opportunities import router as opportunities_router
from app.api.routes.contacts import router as contacts_router
from app.api.routes.research import router as research_router
from app.api.routes.scoring import router as scoring_router
from app.api.routes.outreach import router as outreach_router
from app.api.routes.sources import router as sources_router
from app.api.routes.alerts import router as alerts_router
from app.api.routes.matches import router as matches_router

app = FastAPI(title="Market Broker CRM API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/health", tags=["health"])
app.include_router(whatsapp_router, prefix="/webhooks", tags=["webhooks"])
app.include_router(opportunities_router, prefix="/opportunities", tags=["opportunities"])
app.include_router(contacts_router, prefix="/contacts", tags=["contacts"])
app.include_router(research_router, prefix="/research", tags=["research"])
app.include_router(scoring_router, prefix="/scoring", tags=["scoring"])
app.include_router(outreach_router, prefix="/outreach", tags=["outreach"])
app.include_router(sources_router, prefix="/sources", tags=["sources"])
app.include_router(alerts_router, prefix="/alerts", tags=["alerts"])
app.include_router(matches_router, prefix="/matches", tags=["matches"])
