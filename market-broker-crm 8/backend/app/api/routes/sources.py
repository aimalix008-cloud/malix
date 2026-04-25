from fastapi import APIRouter, BackgroundTasks
from app.db.session import SessionLocal
from app.db.models import Source, SourceEvent
from app.services.source_ingest import ingest_raw_source, ingest_fda_shortages, ingest_ebay_surges
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class IngestRequest(BaseModel):
    source_type: str
    source_name: str
    raw_text: str
    source_url: Optional[str] = None
    external_id: Optional[str] = None
    auto_extract: bool = True

@router.get("")
async def list_sources():
    db = SessionLocal()
    try:
        sources = db.query(Source).order_by(Source.created_at.desc()).all()
        result = []
        for s in sources:
            ec = db.query(SourceEvent).filter(SourceEvent.source_id == s.id).count()
            result.append({"id": s.id, "source_type": s.source_type, "source_name": s.source_name, "source_url": s.source_url, "event_count": ec, "created_at": s.created_at.isoformat() if s.created_at else None})
        return {"items": result}
    finally:
        db.close()

@router.get("/events")
async def list_source_events(source_type: Optional[str] = None, status: Optional[str] = None, limit: int = 50):
    db = SessionLocal()
    try:
        q = db.query(SourceEvent)
        if source_type: q = q.filter(SourceEvent.source_type == source_type)
        if status: q = q.filter(SourceEvent.status == status)
        events = q.order_by(SourceEvent.ingested_at.desc()).limit(limit).all()
        return {"items": [{"id": e.id, "source_type": e.source_type, "source_name": e.source_name, "source_url": e.source_url, "status": e.status, "raw_text": (e.raw_text or "")[:200], "ingested_at": e.ingested_at.isoformat() if e.ingested_at else None} for e in events]}
    finally:
        db.close()

@router.post("/ingest")
async def ingest_source(body: IngestRequest):
    result = ingest_raw_source(source_type=body.source_type, source_name=body.source_name, raw_text=body.raw_text, source_url=body.source_url, external_id=body.external_id, auto_extract=body.auto_extract)
    return {"status": "ok", **result}

@router.post("/ingest/fda")
async def ingest_fda(background_tasks: BackgroundTasks):
    background_tasks.add_task(ingest_fda_shortages)
    return {"status": "queued", "message": "FDA shortage ingestion started"}

@router.post("/ingest/ebay")
async def ingest_ebay(body: dict, background_tasks: BackgroundTasks):
    keywords = body.get("keywords", [])
    baselines = body.get("baselines", {})
    if not keywords:
        return {"status": "error", "message": "Provide keywords list"}
    background_tasks.add_task(ingest_ebay_surges, keywords, baselines)
    return {"status": "queued", "keywords": keywords}
