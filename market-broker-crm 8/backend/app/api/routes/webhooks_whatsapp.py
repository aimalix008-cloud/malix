from fastapi import APIRouter, Request, Response, HTTPException
from app.core.config import settings
from app.db.session import SessionLocal
from app.db.models import Source, SourceEvent, AuditLog
from app.services.openai_client import extract_opportunity, rank_opportunity
from sqlalchemy.exc import SQLAlchemyError
import json

router = APIRouter()


@router.get("/whatsapp")
async def verify(request: Request):
    """WhatsApp webhook verification challenge handler."""
    mode = request.query_params.get("hub.mode")
    challenge = request.query_params.get("hub.challenge")
    token = request.query_params.get("hub.verify_token")
    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        return Response(content=challenge or "", media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/whatsapp")
async def receive(request: Request):
    """Receive and store WhatsApp webhook payloads, then queue extraction."""
    payload = await request.json()
    db = SessionLocal()
    try:
        # Find or create the WhatsApp source
        source = db.query(Source).filter(Source.source_type == "whatsapp").first()
        if not source:
            source = Source(
                source_type="whatsapp",
                source_name="WhatsApp Business",
                source_url="https://business.whatsapp.com"
            )
            db.add(source)
            db.commit()
            db.refresh(source)

        # Extract message text from payload
        raw_text = ""
        try:
            messages = payload.get("entry", [{}])[0].get("changes", [{}])[0].get("value", {}).get("messages", [])
            if messages:
                raw_text = messages[0].get("text", {}).get("body", "")
        except (IndexError, KeyError):
            pass

        # Store the raw event
        event = SourceEvent(
            source_id=source.id,
            source_type="whatsapp",
            source_name="WhatsApp Business",
            raw_json=payload,
            raw_text=raw_text or json.dumps(payload),
            status="received"
        )
        db.add(event)
        db.commit()
        db.refresh(event)

        # Audit log
        audit = AuditLog(
            entity_type="source_event",
            entity_id=event.id,
            action="whatsapp_webhook_received",
            payload={"source_id": source.id, "has_text": bool(raw_text)}
        )
        db.add(audit)
        db.commit()

        # Queue async extraction (simplified: trigger inline for MVP)
        if raw_text:
            extracted = extract_opportunity(raw_text)
            event.status = "extracted"
            event.raw_json = {**payload, "extracted": extracted}
            db.commit()

        return {"status": "received", "event_id": event.id}

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()
