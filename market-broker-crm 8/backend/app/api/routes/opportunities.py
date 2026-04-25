from fastapi import APIRouter, HTTPException
from app.db.session import SessionLocal
from app.db.models import Opportunity, AuditLog
from app.services.openai_client import extract_opportunity, rank_opportunity, draft_outreach
from pydantic import BaseModel
from typing import Optional
import uuid

router = APIRouter()


class CreateOpportunityRequest(BaseModel):
    title: str
    type: str
    raw_text: Optional[str] = None
    urgency: Optional[str] = "unknown"
    quoted_price: Optional[float] = None
    currency: Optional[str] = "USD"
    quantity: Optional[float] = None
    confidence: Optional[float] = 0.0
    score: Optional[int] = 0


@router.get("")
async def list_opportunities(status: Optional[str] = None, min_score: Optional[int] = None):
    db = SessionLocal()
    try:
        q = db.query(Opportunity)
        if status:
            q = q.filter(Opportunity.status == status)
        if min_score is not None:
            q = q.filter(Opportunity.score >= min_score)
        items = q.order_by(Opportunity.score.desc()).limit(100).all()
        return {"items": [
            {
                "id": o.id,
                "title": o.title,
                "type": o.type,
                "score": o.score,
                "urgency": o.urgency,
                "status": o.status,
                "confidence": o.confidence,
                "quoted_price": float(o.quoted_price) if o.quoted_price else None,
                "currency": o.currency,
                "score_reason": o.score_reason,
                "needs_review": o.needs_review,
                "created_at": o.created_at.isoformat() if o.created_at else None
            }
            for o in items
        ]}
    finally:
        db.close()


@router.post("")
async def create_opportunity(body: CreateOpportunityRequest):
    db = SessionLocal()
    try:
        # If raw_text provided, run AI extraction and scoring
        extracted = {}
        score_data = {}

        if body.raw_text:
            extracted = extract_opportunity(body.raw_text)
            score_data = rank_opportunity(extracted)

        opp = Opportunity(
            id=str(uuid.uuid4()),
            title=body.title,
            type=body.type,
            urgency=extracted.get("urgency") or body.urgency,
            confidence=extracted.get("confidence") or body.confidence,
            quoted_price=body.quoted_price,
            currency=body.currency,
            quantity=body.quantity,
            score=score_data.get("overall_score", body.score),
            score_reason=score_data.get("reason"),
            needs_review=extracted.get("needs_review", False),
            status="new"
        )
        db.add(opp)
        db.commit()
        db.refresh(opp)

        return {
            "id": opp.id,
            "title": opp.title,
            "score": opp.score,
            "status": "created",
            "extracted": extracted,
            "scoring": score_data
        }
    finally:
        db.close()


@router.get("/{opportunity_id}")
async def get_opportunity(opportunity_id: str):
    db = SessionLocal()
    try:
        opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
        if not opp:
            raise HTTPException(status_code=404, detail="Opportunity not found")
        return {
            "id": opp.id,
            "title": opp.title,
            "type": opp.type,
            "score": opp.score,
            "urgency": opp.urgency,
            "status": opp.status,
            "confidence": opp.confidence,
            "score_reason": opp.score_reason,
            "needs_review": opp.needs_review,
            "created_at": opp.created_at.isoformat() if opp.created_at else None
        }
    finally:
        db.close()


@router.patch("/{opportunity_id}")
async def update_opportunity(opportunity_id: str, body: dict):
    db = SessionLocal()
    try:
        opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
        if not opp:
            raise HTTPException(status_code=404, detail="Opportunity not found")
        for key, val in body.items():
            if hasattr(opp, key):
                setattr(opp, key, val)
        db.commit()
        return {"status": "updated"}
    finally:
        db.close()
